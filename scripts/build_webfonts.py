"""Convert the six OTFs in a Seiji release into a versioned Web bundle."""

import argparse
import hashlib
import io
import json
import re
import tempfile
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from fontTools.ttLib import TTFont, TTLibError, woff2


FAMILIES = (
    ("SeijiMincho", ("Seiji Mincho", "Nagame Seiji")),
    ("SeijiGothic", ("Seiji Gothic", "Nagame Seiji Sans")),
    ("SeijiMaruGothic", ("Seiji Maru Gothic",)),
)
WEIGHTS = (("Regular", 400), ("Bold", 700))
VERSION = re.compile(r"v(?:0|[1-9][0-9]*)\.[0-9]{3}")
CHECKSUM_LINE = re.compile(r"([0-9a-f]{64})  (.+)")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_release(path):
    """Verify the release manifest and read only the sources needed for this build."""
    required = {
        f"{stem}-{style}.otf"
        for stem, _ in FAMILIES
        for style, _ in WEIGHTS
    } | {"OFL.txt"}
    with ZipFile(path) as archive:
        names = [entry.filename for entry in archive.infolist() if not entry.is_dir()]
        if len(names) != len(set(names)):
            raise ValueError("duplicate file names in the release ZIP")
        expected = {}
        for line in archive.read("SHA256SUMS").decode("utf-8").splitlines():
            match = CHECKSUM_LINE.fullmatch(line)
            if not match or match[2] in expected:
                raise ValueError("invalid or duplicate entry in SHA256SUMS")
            expected[match[2]] = match[1]
        if set(expected) != set(names) - {"SHA256SUMS"} or not required <= expected.keys():
            raise ValueError("the ZIP, SHA256SUMS and required OTF/OFL files do not agree")

        files = {}
        for name, digest in expected.items():
            data = archive.read(name)
            if sha256(data) != digest:
                raise ValueError(f"SHA-256 mismatch for {name}")
            if name in required:
                files[name] = data
    if b"SIL OPEN FONT LICENSE" not in files["OFL.txt"]:
        raise ValueError("OFL.txt is missing the SIL Open Font License text")
    return files


def normalized_head(data):
    # Ignore only checkSumAdjustment and the lossless-transform flag used by WOFF2.
    flags = int.from_bytes(data[16:18], "big") & ~(1 << 11)
    return data[:8] + b"\0" * 4 + data[12:16] + flags.to_bytes(2, "big") + data[18:]


def convert_otf(source, postscript_name, weight, version):
    with TTFont(io.BytesIO(source), lazy=True) as original:
        names = original["name"]
        if (original.sfntVersion != "OTTO"
                or names.getDebugName(6) != postscript_name
                or names.getDebugName(5) != f"Version {version[1:]}"
                or original["OS/2"].usWeightClass != weight
                or not names.getDebugName(0)
                or names.getDebugName(13) != "SIL Open Font License 1.1"):
            raise ValueError(f"{postscript_name}.otf does not match the release tag or font metadata")

        output = io.BytesIO()
        # Disable table transforms and retain all characters and OpenType features.
        woff2.compress(io.BytesIO(source), output, transform_tables=())
        result = output.getvalue()
        with TTFont(io.BytesIO(result), lazy=True) as converted:
            if (converted.flavor != "woff2" or converted.sfntVersion != original.sfntVersion
                    or set(converted.reader.keys()) != set(original.reader.keys())
                    or converted.flavorData.metaData is not None):
                raise ValueError(f"unexpected format or tables in {postscript_name} WOFF2")
            for tag in original.reader.keys():
                before, after = original.reader[tag], converted.reader[tag]
                if tag == "head":
                    before, after = normalized_head(before), normalized_head(after)
                if before != after:
                    raise ValueError(f"{postscript_name} WOFF2 changed the {tag} table")
    return result


def font_rule(family, filename, weight):
    return (
        "@font-face {\n"
        f'  font-family: "{family}";\n'
        f'  src: url("./{filename}") format("woff2");\n'
        "  font-style: normal;\n"
        f"  font-weight: {weight};\n"
        "  font-display: swap;\n"
        "}\n"
    )


def build_bundle(archive, version, output_dir):
    if VERSION.fullmatch(version) is None:
        raise ValueError("expected a release tag such as v0.900")
    release = read_release(archive)
    output = output_dir / version
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output_dir) as staging:
        bundle = Path(staging)
        assets = []
        rules = [f"/* Seiji {version}. SIL Open Font License 1.1, see OFL.txt. */\n"]
        for stem, aliases in FAMILIES:
            for style, weight in WEIGHTS:
                name = f"{stem}-{style}"
                source = release[name + ".otf"]
                woff = convert_otf(source, name, weight, version)
                digest = sha256(woff)
                filename = f"{name}-{digest[:16]}.woff2"
                (bundle / filename).write_bytes(woff)
                rules.extend(font_rule(family, filename, weight) for family in aliases)
                assets.append({
                    "source": name + ".otf",
                    "source_sha256": sha256(source),
                    "file": filename,
                    "sha256": digest,
                    "bytes": len(woff),
                    "weight": weight,
                    "families": list(aliases),
                })
        (bundle / "OFL.txt").write_bytes(release["OFL.txt"])
        (bundle / "fonts.css").write_text("\n".join(rules), encoding="utf-8")
        manifest = {
            "version": version,
            "release": f"https://github.com/metasta/seiji-fonts/releases/tag/{version}",
            "stylesheet": "fonts.css",
            "license": "OFL.txt",
            "fonts": assets,
        }
        (bundle / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        if output.exists():
            same_files = output.is_dir() and (
                {path.name for path in output.iterdir()} == {path.name for path in bundle.iterdir()}
            )
            if not same_files or any(
                (output / path.name).read_bytes() != path.read_bytes() for path in bundle.iterdir()
            ):
                raise ValueError(f"{output} already exists and differs from the generated bundle")
        else:
            bundle.rename(output)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", required=True, type=Path, help="Seiji release ZIP")
    parser.add_argument("--version", required=True, help="release tag, for example v0.900")
    parser.add_argument("--output-dir", required=True, type=Path, help="parent of the version directory")
    args = parser.parse_args()
    try:
        print(build_bundle(args.zip, args.version, args.output_dir))
    except (BadZipFile, ImportError, KeyError, OSError, TTLibError, ValueError) as err:
        parser.exit(1, f"Cannot build Seiji Web fonts: {err}\n")


if __name__ == "__main__":
    main()

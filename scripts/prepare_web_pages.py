"""Assemble a Pages snapshot while retaining fonts referenced by recent CSS."""
import argparse
import json
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

from build_webfonts import FAMILIES, VERSION, WEIGHTS, build_bundle, sha256


KEEP_RELEASES = 3
DIGEST = re.compile(r"[0-9a-f]{64}")
DOCUMENTS = {"fonts.css", "manifest.json", "OFL.txt"}
FONT_FILES = tuple(
    re.compile(fr"{stem}-{style}-[0-9a-f]{{16}}\.woff2")
    for stem, _ in FAMILIES
    for style, _ in WEIGHTS
)


def fetch(base_url, relative, snapshot=None):
    query = "?" + urlencode({"snapshot": snapshot}) if snapshot else ""
    with urlopen(f"{base_url.rstrip('/')}/{relative}{query}", timeout=60) as response:
        return response.read()


def previous_releases(base_url, snapshot):
    if base_url is None:
        return {}
    try:
        prior = json.loads(fetch(base_url, "latest.json", snapshot))
    except HTTPError as error:
        if error.code == 404:
            return {}
        raise

    releases = prior["releases"]
    if (prior["schema_version"] != 1 or not 1 <= len(releases) <= KEEP_RELEASES
            or prior["version"] != next(iter(releases))):
        raise ValueError("invalid Pages release index")
    for version, receipt in releases.items():
        files = receipt["files"]
        font_names = files.keys() - DOCUMENTS
        if (not VERSION.fullmatch(version) or not DIGEST.fullmatch(receipt["archive_sha256"])
                or not DOCUMENTS <= files.keys() or len(font_names) != len(FONT_FILES)
                or not all(sum(bool(pattern.fullmatch(name)) for name in font_names) == 1 for pattern in FONT_FILES)
                or not all(DIGEST.fullmatch(digest) for digest in files.values())):
            raise ValueError(f"invalid Pages bundle for {version}")
    return releases


def restore_version(base_url, releases_dir, version, receipt):
    directory = releases_dir / version
    directory.mkdir(parents=True)
    for filename, digest in receipt["files"].items():
        data = fetch(base_url, f"releases/{version}/{filename}")
        if sha256(data) != digest:
            raise ValueError(f"published file hash does not match: {version}/{filename}")
        (directory / filename).write_bytes(data)


def prepare(archive, version, output, base_url, snapshot):
    if not VERSION.fullmatch(version):
        raise ValueError("expected a release tag such as v0.900")
    prior = previous_releases(base_url, snapshot)
    if output.exists() and any(output.iterdir()):
        raise ValueError("use an empty output directory")
    web = output / "web"
    releases_dir = web / "releases"
    archive_hash = sha256(archive.read_bytes())
    if version in prior:
        if prior[version]["archive_sha256"] != archive_hash:
            raise ValueError(f"the published release archive has changed: {version}")
        selected = prior[version]
        restore_version(base_url, releases_dir, version, selected)
    else:
        bundle = build_bundle(archive, version, releases_dir)
        selected = {
            "archive_sha256": archive_hash,
            "files": {path.name: sha256(path.read_bytes()) for path in sorted(bundle.iterdir())},
        }
    releases = {version: selected}
    for older, receipt in prior.items():
        if older == version or len(releases) == KEEP_RELEASES:
            continue
        restore_version(base_url, releases_dir, older, receipt)
        releases[older] = receipt

    css = (releases_dir / version / "fonts.css").read_text(encoding="utf-8")
    css = css.replace('url("./', f'url("./releases/{version}/')
    css = css.replace("see OFL.txt", f"see releases/{version}/OFL.txt")
    (web / "latest.css").write_text(css, encoding="utf-8")
    index = {"schema_version": 1, "version": version, "releases": releases}
    (web / "latest.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    release_url = f"https://github.com/metasta/seiji-fonts/releases/tag/{version}"
    (web / "index.html").write_text(f"""<!doctype html>
<html lang="ja">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>青磁のWebフォント</title>
<h1>青磁のWebフォント</h1>
<p>現在の配信版は <a href="{release_url}">{version}</a> です。</p>
<ul>
<li><a href="latest.css">最新版を参照するCSS</a></li>
<li><a href="releases/{version}/fonts.css">版を固定するCSS</a></li>
<li><a href="releases/{version}/OFL.txt">SIL Open Font License 1.1</a></li>
<li><a href="https://github.com/metasta/seiji-fonts/blob/main/docs/webfonts.md">利用方法</a></li>
</ul>
</html>
""", encoding="utf-8")
    print(f"Pages snapshot: {version} ({', '.join(releases)})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--previous-pages", help="public URL of the existing web directory")
    parser.add_argument("--snapshot", help="cache key for fetching the current release index")
    args = parser.parse_args()
    prepare(args.zip, args.version, args.output_dir, args.previous_pages, args.snapshot)


if __name__ == "__main__":
    main()

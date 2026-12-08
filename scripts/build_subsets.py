"""Build audited, versioned Seiji subsets.

Each face is audited before splitting. Unsupported dependencies use the
validated full WOFF2 face, preserving automatic delivery of future releases.
"""

import copy
import io
import json
import re
import tempfile
import unicodedata
from fontTools.unicodedata import script
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont, woff2

from build_webfonts import FAMILIES, VERSION, WEIGHTS, convert_otf, font_rule, read_release, sha256
from font_partition import PartitionError, analyze_context_dependencies, context_codepoints
from split_profile import UnsupportedSplitProfile, require_safe_split


PROFILE = "split-v1"
PREFIX = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


def is_han_codepoint(point):
    """Recognize CJK ideographs, keeping punctuation, radicals and numbers in core."""
    return (0x3400 <= point <= 0x4DBF or 0x4E00 <= point <= 0x9FFF
            or 0xF900 <= point <= 0xFAFF or 0x20000 <= point <= 0x3FFFF)


def variation_sequences(font):
    return {(base, selector): glyph
            for table in font["cmap"].tables if table.format == 14
            for selector, records in table.uvsDict.items() for base, glyph in records}


def core_codepoints(font, extra_core_codepoints=()):
    """Return non-Han except Hangul, calt dependencies, UVS and explicit additions."""
    cmap = font.getBestCmap()
    if cmap is None:
        raise PartitionError("Unicode cmap is missing")
    core = {point for point in cmap if not is_han_codepoint(point) and script(chr(point)) != "Hang"}
    core.update(point for point in cmap if unicodedata.category(chr(point)).startswith("M"))
    # Shapers may canonically normalize compatibility ideographs before GSUB.
    # Their encoded form and decomposition must select the same physical face.
    # Hangul normalization is covered by the single complete Hangul resource.
    for point in cmap:
        if is_han_codepoint(point):
            decomposition = unicodedata.normalize("NFD", chr(point))
            if decomposition != chr(point):
                core.add(point)
                core.update(ord(char) for char in decomposition if ord(char) in cmap)
    core.update(context_codepoints(font))
    for base, selector in variation_sequences(font):
        core.update((base, selector))
    extra_core_codepoints = set(extra_core_codepoints)
    if any(not isinstance(point, int) or isinstance(point, bool)
           or not 0 <= point <= 0x10FFFF for point in extra_core_codepoints):
        raise ValueError("extra core contains an invalid Unicode codepoint")
    core.update(set(extra_core_codepoints) & cmap.keys())
    return core


required_core_codepoints = core_codepoints


def unicode_range(points):
    """Serialize a codepoint set without broadening its CSS character coverage."""
    values = sorted(set(points))
    if not values:
        raise ValueError("an empty unicode-range would select the entire font")
    ranges = []
    start = previous = values[0]
    for point in values[1:]:
        if point == previous + 1:
            previous = point
            continue
        ranges.append((start, previous))
        start = previous = point
    ranges.append((start, previous))
    return ",".join(f"U+{start:04X}" if start == end else f"U+{start:04X}-{end:04X}"
                    for start, end in ranges)


def _names(font):
    return {(record.nameID, record.platformID, record.platEncID, record.langID,
             record.toBytes()) for record in font["name"].names}


def _global_metrics(font):
    result = {"unitsPerEm": font["head"].unitsPerEm}
    for table, fields in {
        "hhea": ("ascent", "descent", "lineGap"),
        "vhea": ("ascent", "descent", "lineGap"),
        "OS/2": ("sTypoAscender", "sTypoDescender", "sTypoLineGap", "usWinAscent",
                 "usWinDescent", "sxHeight", "sCapHeight", "usWeightClass"),
        "post": ("italicAngle", "underlinePosition", "underlineThickness"),
    }.items():
        if table in font:
            for field in fields:
                if hasattr(font[table], field):
                    result[f"{table}.{field}"] = getattr(font[table], field)
    return result


def _v_origin(font, glyph):
    if "VORG" not in font:
        return None
    table = font["VORG"]
    return table.VOriginRecords.get(glyph, table.defaultVertOriginY)


def _assert_preserved(original, converted, points):
    expected = {point: glyph for point, glyph in original.getBestCmap().items()
                if point in points}
    if converted.getBestCmap() != expected:
        raise ValueError("subset cmap changed glyph names or requested character coverage")
    if _names(original) != _names(converted):
        raise ValueError("subset changed name, copyright or license records")
    if _global_metrics(original) != _global_metrics(converted):
        raise ValueError("subset changed global line or font metrics")
    for tag in ("vhea", "vmtx", "VORG"):
        if (tag in original) != (tag in converted):
            raise ValueError(f"subset changed availability of the {tag} table")
    retained = set(converted.getGlyphOrder())
    if not retained <= set(original.getGlyphOrder()):
        raise ValueError("subset introduced or renamed glyphs")
    for glyph in retained:
        for tag in ("hmtx", "vmtx"):
            if tag in original and original[tag].metrics[glyph] != converted[tag].metrics[glyph]:
                raise ValueError(f"subset changed {tag} metrics for {glyph}")
        if _v_origin(original, glyph) != _v_origin(converted, glyph):
            raise ValueError(f"subset changed the vertical origin of {glyph}")
    expected_uvs = {key: glyph for key, glyph in variation_sequences(original).items()
                    if key[0] in points and key[1] in points}
    if variation_sequences(converted) != expected_uvs:
        raise ValueError("subset changed requested cmap14 variation sequences")


def _convert_subset(font, points):
    modified = copy.deepcopy(font)
    options = subset.Options()
    options.layout_features = ["*"]
    options.layout_scripts = ["*"]
    options.layout_closure = True
    options.glyph_names = True
    options.name_IDs = ["*"]
    options.name_languages = ["*"]
    options.name_legacy = True
    options.notdef_glyph = True
    options.notdef_outline = True
    options.recalc_bounds = False
    options.recalc_timestamp = False
    # Do not remove hinting or known font tables as a size optimization.
    options.hinting = True
    options.drop_tables = []
    worker = subset.Subsetter(options=options)
    worker.populate(unicodes=sorted(points))
    worker.subset(modified)
    modified.flavor = None
    modified.recalcBBoxes = False
    modified.recalcTimestamp = False
    otf = io.BytesIO()
    modified.save(otf, reorderTables=False)
    output = io.BytesIO()
    woff2.compress(io.BytesIO(otf.getvalue()), output, transform_tables=())
    data = output.getvalue()
    with TTFont(io.BytesIO(data)) as converted:
        _assert_preserved(font, converted, points)
        glyph_count = len(converted.getGlyphOrder())
    return data, glyph_count


def subset_face(font, han_partitions, *, family_names=None, weight=None,
                filename_prefix=None, duplicate_combining_marks=True,
                extra_core_codepoints=()):
    """Return an in-memory face bundle, leaving the input TTFont unchanged.

    ``han_partitions`` is a list of disjoint codepoint sets covering every character outside core (Han and a single Hangul group). Core characters are removed before checking overlap.
    Assets contain ``file``, ``data`` (bytes), ``bytes`` (length), ``codepoints``,
    ``unicode_range``, ``label`` and ``glyph_count``. ``css`` includes all aliases.

    The optional combining-mark experiment repeats mark coverage in each Han
    asset, including its CSS range. Core is declared last in that experiment so
    an isolated mark still prefers core. This preserves grapheme clusters across the split boundary; it is the
    default verified in Safari and Chromium. Disabling it is for comparisons.
    """
    if font.sfntVersion != "OTTO" or "CFF " not in font:
        raise ValueError("this split profile requires a Seiji CFF OTF")
    cmap = font.getBestCmap()
    if cmap is None:
        raise ValueError("Unicode cmap is missing")
    extra_core_codepoints = set(extra_core_codepoints)
    analysis = analyze_context_dependencies(font)
    core = core_codepoints(font, extra_core_codepoints)
    require_safe_split(font, set(analysis["codepoints"]), core_points=core)
    prefix = filename_prefix or font["name"].getDebugName(6)
    if not prefix or PREFIX.fullmatch(prefix) is None:
        raise ValueError("unsafe subset filename prefix")
    if family_names is None:
        family_names = next((aliases for stem, aliases in FAMILIES
                             if prefix.startswith(stem + "-")), None)
        if family_names is None:
            family_names = (font["name"].getDebugName(1),)
    family_names = list(family_names)
    if not family_names or any(not name or any(c in name for c in '\\"\n\r')
                               for name in family_names):
        raise ValueError("unsafe or missing CSS family name")
    weight = font["OS/2"].usWeightClass if weight is None else weight
    if not isinstance(weight, int) or not 1 <= weight <= 1000:
        raise ValueError("invalid CSS font weight")
    required_han = set(cmap) - core
    marks = {point for point in cmap if unicodedata.category(chr(point)).startswith("M")}
    # HarfBuzz may insert a dotted circle before a standalone combining mark.
    # It must remain available inside whichever physical face renders the mark.
    if 0x25CC in cmap:
        marks.add(0x25CC)
    groups, assigned = [("core", core)], set()
    for index, requested in enumerate(han_partitions, start=1):
        if any(not isinstance(point, int) or isinstance(point, bool)
               or not 0 <= point <= 0x10FFFF for point in requested):
            raise ValueError("partition contains an invalid Unicode codepoint")
        points = set(requested) & required_han
        if points & assigned:
            raise ValueError("Han partitions overlap outside core")
        assigned.update(points)
        if points:
            groups.append((f"part{index:03d}", points | marks if duplicate_combining_marks else points))
    if assigned != required_han:
        missing = sorted(required_han - assigned)
        raise ValueError(f"Han partitions leave {len(missing)} characters unassigned: {missing[:12]}")
    if duplicate_combining_marks:
        groups = groups[1:] + groups[:1]
    assets, rules = [], []
    for label, points in groups:
        data, glyph_count = _convert_subset(font, points)
        digest = sha256(data)
        filename = f"{prefix}-{label}-{digest[:16]}.woff2"
        css_range = unicode_range(points)
        assets.append({"file": filename, "data": data, "bytes": len(data),
                       "sha256": digest, "label": label, "codepoints": sorted(points),
                       "unicode_range": css_range, "glyph_count": glyph_count})
        for family in family_names:
            rules.append("@font-face {\n"
                         f'  font-family: "{family}";\n'
                         f'  src: url("./{filename}") format("woff2");\n'
                         "  font-style: normal;\n"
                         f"  font-weight: {weight};\n"
                         "  font-display: swap;\n"
                         f"  unicode-range: {css_range};\n"
                         "}\n")
    return {"profile": PROFILE, "source": prefix + ".otf", "families": family_names,
            "weight": weight, "assets": assets, "css": "\n".join(rules),
            "full_fallback": False,
            "core_codepoints": sorted(core),
            "extra_core_codepoints": sorted(set(extra_core_codepoints) & cmap.keys()),
            "context_codepoints": analysis["codepoints"],
            "context_pattern_count": analysis["pattern_count"],
            "duplicate_combining_marks": duplicate_combining_marks,
            "total_bytes": sum(asset["bytes"] for asset in assets)}


def build_subset_bundle(archive, version, output_dir, han_partitions, *,
                        duplicate_combining_marks=True, extra_core_codepoints=()):
    """Validate a release and write a separate ``output_dir/version`` bundle.

    This writes only the split CSS/manifest, split fonts and matching OFL. It
    neither replaces nor regenerates the distribution's full-font bundle.
    A face with an unaudited profile uses the already validated full WOFF2;
    source/metadata errors and subset-generation errors still stop the build.
    Existing output is accepted only when every generated file is identical.
    Partitions may also be a callable ``font -> list[set[int]]``; that policy is
    evaluated separately for each face, including a face's newly added Han.
    Extra core characters are additive and may likewise be a callable per face.
    """
    if VERSION.fullmatch(version) is None:
        raise ValueError("expected a release tag such as v0.900")
    release = read_release(archive)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / version
    rules = [f"/* Seiji {version}; {PROFILE}; SIL Open Font License 1.1, see OFL.txt. */\n"]
    faces = []
    with tempfile.TemporaryDirectory(dir=output_dir) as staging:
        bundle = Path(staging)
        for stem, aliases in FAMILIES:
            for style, weight in WEIGHTS:
                name = f"{stem}-{style}"
                source = release[name + ".otf"]
                # Reuse the full builder's metadata and exact-table validation.
                full = convert_otf(source, name, weight, version)
                with TTFont(io.BytesIO(source)) as font:
                    try:
                        partitions = han_partitions(font) if callable(han_partitions) else han_partitions
                        extra = (extra_core_codepoints(font) if callable(extra_core_codepoints)
                                 else extra_core_codepoints)
                        face = subset_face(font, partitions, family_names=aliases,
                                           weight=weight, filename_prefix=name,
                                           duplicate_combining_marks=duplicate_combining_marks,
                                           extra_core_codepoints=extra)
                    except (UnsupportedSplitProfile, PartitionError) as error:
                        digest = sha256(full)
                        filename = f"{name}-{digest[:16]}.woff2"
                        asset = {"file": filename, "data": full, "bytes": len(full),
                                 "sha256": digest, "label": "full", "unicode_range": None,
                                 "codepoints": sorted(font.getBestCmap()),
                                 "glyph_count": len(font.getGlyphOrder())}
                        face = {"profile": PROFILE, "source": name + ".otf",
                                "families": list(aliases), "weight": weight,
                                "assets": [asset], "full_fallback": True,
                                "fallback_reason": str(error),
                                "duplicate_combining_marks": False,
                                "total_bytes": len(full),
                                "css": "\n".join(font_rule(family, filename, weight)
                                                   for family in aliases)}
                rules.append(face.pop("css"))
                for asset in face["assets"]:
                    (bundle / asset["file"]).write_bytes(asset.pop("data"))
                face.update(source_sha256=sha256(source), full_woff2_bytes=len(full),
                            full_woff2_sha256=sha256(full))
                faces.append(face)
        css = "\n".join(rules)
        manifest = {"version": version, "profile": PROFILE,
                    "release": f"https://github.com/metasta/seiji-fonts/releases/tag/{version}",
                    "stylesheet": PROFILE + ".css", "license": "OFL.txt", "fonts": faces,
                    "full_fallback": any(face["full_fallback"] for face in faces),
                    "fallback_faces": [{"source": face["source"],
                                        "reason": face["fallback_reason"]}
                                       for face in faces if face["full_fallback"]],
                    "duplicate_combining_marks": duplicate_combining_marks}
        (bundle / (PROFILE + ".css")).write_text(css, encoding="utf-8")
        (bundle / (PROFILE + ".json")).write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (bundle / "OFL.txt").write_bytes(release["OFL.txt"])
        if output.exists():
            same_names = output.is_dir() and {p.name for p in output.iterdir()} == {
                p.name for p in bundle.iterdir()}
            if not same_names or any((output / p.name).read_bytes() != p.read_bytes()
                                     for p in bundle.iterdir()):
                raise ValueError(f"{output} already exists and differs from the subset bundle")
        else:
            bundle.rename(output)
    return {"directory": str(output), "manifest": manifest, "css": css}

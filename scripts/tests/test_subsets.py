"""Subset delivery must preserve coverage or retain the validated full face.

These tests generate tiny, original CFF fonts at runtime. No public release ZIP,
upstream font binary, network access or HarfBuzz executable is required.
"""

import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_subsets as subsets
from build_webfonts import FAMILIES, WEIGHTS, convert_otf, sha256
from split_profile import UnsupportedSplitProfile


HAN = {0x8336, 0x5BA4}  # 茶、室: neither is a Latin calt dependency.


def synthetic_font(postscript="SeijiMincho-Regular", weight=400, *, unsafe=False,
                   version="0.900", extra_cmap=None, features=None):
    order = [".notdef", "space", "a", "b", "b.alt", "uni8336", "uni5BA4", "han.liga"]
    cmap = {0x20: "space", 0x61: "a", 0x62: "b", 0x8336: "uni8336", 0x5BA4: "uni5BA4"}
    cmap.update(extra_cmap or {})
    order.extend(glyph for glyph in dict.fromkeys(cmap.values()) if glyph not in order)
    builder = FontBuilder(1000, isTTF=False)
    builder.setupGlyphOrder(order)
    builder.setupCharacterMap(cmap)
    builder.setupHorizontalMetrics({glyph: (1000, 0) for glyph in order})
    builder.setupHorizontalHeader(ascent=880, descent=-120)
    style = "Bold" if weight == 700 else "Regular"
    builder.setupNameTable({
        "familyName": "Original synthetic subset test font", "styleName": style,
        "fullName": postscript, "psName": postscript,
        "uniqueFontIdentifier": postscript + ":" + version,
        "version": "Version " + version,
        "copyright": "Original geometric test glyphs; no upstream font data.",
        "licenseDescription": "SIL Open Font License 1.1",
    })
    builder.setupOS2(sTypoAscender=880, sTypoDescender=-120,
                     usWinAscent=880, usWinDescent=120, usWeightClass=weight)
    builder.setupPost()
    charstrings = {}
    for index, glyph in enumerate(order):
        pen = T2CharStringPen(1000, None)
        if glyph != "space":
            left = 20 + 10 * index
            pen.moveTo((left, 0))
            pen.lineTo((left + 400, 0))
            pen.lineTo((left + 400, 700))
            pen.lineTo((left, 700))
            pen.closePath()
        charstrings[glyph] = pen.getCharString()
    builder.setupCFF(postscript, {"FullName": postscript,
                                  "FamilyName": "Original synthetic subset test font",
                                  "Weight": style}, charstrings, {})
    builder.setupMaxp()
    features = features or "feature calt { sub a b' by b.alt; } calt;"
    if unsafe:
        features += " feature liga { sub uni8336 uni5BA4 by han.liga; } liga;"
    addOpenTypeFeaturesFromString(builder.font, features)
    builder.font["head"].created = builder.font["head"].modified = 3_000_000_000
    builder.font.recalcTimestamp = False
    output = io.BytesIO()
    builder.font.save(output)
    return output.getvalue()


def synthetic_release(path, *, unsafe_first=False, wrong_metadata=False):
    files = {"OFL.txt": b"SIL OPEN FONT LICENSE Version 1.1\nSynthetic test fixture.\n"}
    for stem, _ in FAMILIES:
        for style, weight in WEIGHTS:
            name = f"{stem}-{style}"
            first = name == "SeijiMincho-Regular"
            files[name + ".otf"] = synthetic_font(
                name, weight, unsafe=unsafe_first and first,
                version="0.901" if wrong_metadata and first else "0.900")
    files["SHA256SUMS"] = "".join(f"{sha256(data)}  {name}\n"
                                   for name, data in sorted(files.items())).encode()
    with ZipFile(path, "w", ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return files


class SubsetTests(unittest.TestCase):
    def font(self, **kwargs):
        return TTFont(io.BytesIO(synthetic_font(**kwargs)))

    def test_empty_range_is_rejected(self):
        with self.assertRaises(ValueError):
            subsets.unicode_range(set())
        self.assertEqual(subsets.unicode_range({0x61, 0x62, 0x8336}), "U+0061-0062,U+8336")

    def test_hangul_tones_need_a_single_physical_group(self):
        syllables = {0xAC00, 0xAC01}
        tones = {0x302E, 0x302F}
        data = synthetic_font(extra_cmap={0xAC00: "ga", 0xAC01: "gag", 0x302E: "tone", 0x302F: "tone2"},
                              features="feature calt { sub a b' by b.alt; } calt; feature ccmp { sub [ga gag] tone' by b.alt; } ccmp;")
        with TTFont(io.BytesIO(data)) as font:
            result = subsets.subset_face(font, [HAN, syllables])
            asset = next(a for a in result["assets"] if 0xAC00 in a["codepoints"])
            with TTFont(io.BytesIO(asset["data"])) as subset:
                self.assertTrue(syllables | tones <= set(subset.getBestCmap()))
                self.assertIn("b.alt", subset.getGlyphOrder())
            with self.assertRaises(UnsupportedSplitProfile):
                subsets.subset_face(font, [HAN, syllables], duplicate_combining_marks=False)
            with self.assertRaises(UnsupportedSplitProfile):
                subsets.subset_face(font, [HAN, {0xAC00}, {0xAC01}])

    def test_partition_gaps_and_overlaps_are_rejected(self):
        with self.font() as font:
            for partitions in ([], [{0x8336}], [HAN, HAN]):
                with self.subTest(partitions=partitions), self.assertRaises(ValueError):
                    subsets.subset_face(font, partitions)

    def test_safe_subsets_preserve_coverage_metrics_and_context_output(self):
        with self.font() as font:
            source_cmap = dict(font.getBestCmap())
            source_glyphs = list(font.getGlyphOrder())
            result = subsets.subset_face(font, [{0x8336}, {0x5BA4}])
            supported = set()
            for asset in result["assets"]:
                self.assertTrue(asset["unicode_range"])
                with TTFont(io.BytesIO(asset["data"])) as converted:
                    supported.update(converted.getBestCmap())
                    for point, glyph in converted.getBestCmap().items():
                        self.assertEqual(glyph, source_cmap[point])
                        self.assertEqual(converted["hmtx"].metrics[glyph], font["hmtx"].metrics[glyph])
                    if asset["label"] == "core":
                        self.assertIn("b.alt", converted.getGlyphOrder())
                        self.assertIn("calt", {r.FeatureTag for r in converted["GSUB"].table.FeatureList.FeatureRecord})
            self.assertEqual(supported, set(source_cmap))
            self.assertEqual(font.getBestCmap(), source_cmap)
            self.assertEqual(font.getGlyphOrder(), source_glyphs)

    def test_vertical_context_and_static_mark_attachment_keep_the_split(self):
        features = """
        feature vert { sub a by han.liga; } vert;
        feature calt { sub [a han.liga] b' by b.alt; } calt;
        @Top = [ring];
        markClass ring <anchor 0 0> @TopMark;
        feature mkmk {
            lookup Accents {
                lookupflag MarkAttachmentType @Top;
                pos mark acute <anchor 120 0> mark @TopMark;
            } Accents;
        } mkmk;
        """
        with self.font(extra_cmap={0x0301: 'acute',0x030A: 'ring'}, features=features) as font:
            self.assertIn(0x61, subsets.context_codepoints(font))
            result = subsets.subset_face(font, [HAN])
            core = next(asset for asset in result['assets'] if asset['label']=='core')
            with TTFont(io.BytesIO(core['data'])) as output:
                self.assertIn('han.liga',output.getGlyphOrder())
                self.assertEqual(output['GDEF'].table.MarkAttachClassDef.classDefs, {'ring':1})

    def test_compatibility_ideograph_and_canonical_target_share_core(self):
        # U+F900 has canonical decomposition U+8C48. They deliberately use
        # different geometric glyphs so a normalization target cannot disappear.
        pair = {0xF900: "compatF900", 0x8C48: "unified8C48"}
        with self.font(extra_cmap=pair) as font:
            self.assertTrue(pair.keys() <= subsets.core_codepoints(font))
            result = subsets.subset_face(font, [HAN | pair.keys()])
            core = next(asset for asset in result["assets"] if asset["label"] == "core")
            self.assertTrue(pair.keys() <= set(core["codepoints"]))
            with TTFont(io.BytesIO(core["data"])) as converted:
                for point, glyph in pair.items():
                    self.assertEqual(converted.getBestCmap()[point], glyph)
            for asset in result["assets"]:
                if asset["label"] != "core":
                    self.assertTrue(pair.keys().isdisjoint(asset["codepoints"]))

    def test_combining_marks_and_dotted_circle_are_available_in_every_part(self):
        marks = {0x302E: "uni302E", 0x302F: "uni302F"}
        extra = {**marks, 0x25CC: "uni25CC", 0xAC00: "uniAC00"}
        with self.font(extra_cmap=extra) as font:
            core_points = subsets.core_codepoints(font)
            self.assertTrue(set(marks) | {0x25CC} <= core_points)
            self.assertNotIn(0xAC00, core_points)
            result = subsets.subset_face(font, [HAN, {0xAC00}])
            self.assertTrue(result["duplicate_combining_marks"])
            self.assertGreater(len(result["assets"]), 1)
            for asset in result["assets"]:
                with self.subTest(part=asset["label"]):
                    self.assertTrue(set(marks) | {0x25CC} <= set(asset["codepoints"]))
                    with TTFont(io.BytesIO(asset["data"])) as converted:
                        for point in set(marks) | {0x25CC}:
                            self.assertEqual(converted.getBestCmap()[point], extra[point])

    def test_unsafe_han_context_retains_the_validated_full_face(self):
        with self.font(unsafe=True) as font:
            with self.assertRaises(UnsupportedSplitProfile):
                subsets.subset_face(font, [HAN])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = synthetic_release(root / "release.zip", unsafe_first=True)
            result = subsets.build_subset_bundle(root / "release.zip", "v0.900", root / "output",
                                                  lambda font: [HAN])
            manifest = result["manifest"]
            self.assertEqual(len(manifest["fallback_faces"]), 1)
            self.assertEqual(manifest["fallback_faces"][0]["source"], "SeijiMincho-Regular.otf")
            face = next(face for face in manifest["fonts"] if face["full_fallback"])
            asset = face["assets"][0]
            self.assertIsNone(asset["unicode_range"])
            self.assertEqual(asset["label"], "full")
            self.assertIn("core", face["fallback_reason"])
            expected = convert_otf(source["SeijiMincho-Regular.otf"], "SeijiMincho-Regular", 400, "v0.900")
            folder = Path(result["directory"])
            self.assertEqual((folder / asset["file"]).read_bytes(), expected)
            self.assertEqual(asset["sha256"], sha256(expected))
            # Both aliases of the fallback face must cover all characters.
            for rule in result["css"].split("@font-face {")[1:]:
                if asset["file"] in rule:
                    self.assertNotIn("unicode-range:", rule.split("}", 1)[0])
            self.assertEqual(json.loads((folder / "split-v1.json").read_text()), manifest)

    def test_metadata_error_does_not_use_fallback(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            synthetic_release(root / "release.zip", wrong_metadata=True)
            with patch.object(subsets, "subset_face", side_effect=AssertionError("validation must run first")):
                with self.assertRaisesRegex(ValueError, "metadata"):
                    subsets.build_subset_bundle(root / "release.zip", "v0.900", root / "output", [HAN])
            self.assertFalse((root / "output/v0.900").exists())


if __name__ == "__main__":
    unittest.main()

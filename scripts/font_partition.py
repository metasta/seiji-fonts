"""Read GSUB dependencies before assigning code points to Web font chunks.

This module does not modify fonts. A dependency is safe only when all of its
characters select the same physical font resource, not merely the same family.
"""

import argparse
import hashlib
import json
from pathlib import Path

from fontTools.ttLib import TTFont


class PartitionError(ValueError):
    """A font contains dependency data which this reader cannot safely interpret."""


def analyze_context_dependencies(font):
    """Return JSON-serializable evidence for the characters needed by ``calt``.

    All reachable lookup types and context formats are interpreted explicitly.
    Unknown formats, variable feature substitutions and lookup cycles fail.
    Class-zero contexts are expanded conservatively to the font's glyph set.
    """
    if "GSUB" not in font:
        raise PartitionError("GSUB is missing")
    table = font["GSUB"].table
    if getattr(table, "FeatureVariations", None) is not None:
        raise PartitionError("variable GSUB FeatureVariations require an explicit audit")
    roots = sorted({i for record in table.FeatureList.FeatureRecord
                    if record.FeatureTag == "calt"
                    for i in record.Feature.LookupListIndex})
    if not roots:
        raise PartitionError("calt has no lookup roots")
    lookups = table.LookupList.Lookup
    universe = set(font.getGlyphOrder())
    cmap = font.getBestCmap()
    if cmap is None:
        raise ValueError("Unicode cmap is missing")
    direct = {}
    for point, glyph in cmap.items():
        direct.setdefault(glyph, set()).add(point)
    origins = {glyph: set(points) for glyph, points in direct.items()}
    variations = []
    for mapping in font["cmap"].tables:
        if mapping.format != 14:
            continue
        for selector, sequences in mapping.uvsDict.items():
            for base, glyph in sequences:
                glyph = glyph or cmap.get(base)
                if glyph is None:
                    raise ValueError("a variation sequence has no glyph")
                origins.setdefault(glyph, set()).add(base)
                variations.append({"base": base, "selector": selector, "glyph": glyph})

    patterns = []
    substitutions = []
    visited, active, lookup_evidence = set(), set(), []

    def positions(values):
        return [{value} for value in values]

    def class_members(definition, class_id):
        defined = definition.classDefs
        if class_id == 0:
            return universe - {g for g, value in defined.items() if value != 0}
        return {g for g, value in defined.items() if value == class_id}

    def pattern(index, sub_index, kind, back, inputs, ahead, records=()):
        if not inputs or any(not group for group in back + inputs + ahead):
            raise ValueError("empty or malformed context coverage")
        patterns.append({"lookup": index, "subtable": sub_index, "kind": kind,
                         "backtrack": back, "input": inputs, "lookahead": ahead,
                         "nested_lookups": [r.LookupListIndex for r in records]})
        for record in records:
            if not 0 <= record.SequenceIndex < len(inputs):
                raise ValueError("nested lookup sequence index is outside its input")
            walk(record.LookupListIndex)

    def substitution(inputs, outputs):
        if not inputs or not outputs:
            raise ValueError("empty substitution")
        substitutions.append((set(inputs), set(outputs)))

    def inspect(index, sub_index, kind, sub):
        if kind == 7:
            if sub.Format != 1 or sub.ExtensionLookupType == 7:
                raise PartitionError("unsupported or recursive ExtensionSubst")
            return inspect(index, sub_index, sub.ExtensionLookupType, sub.ExtSubTable)
        if kind in (1, 2):
            for before, after in sub.mapping.items():
                substitution([before], [after] if kind == 1 else after)
            return
        if kind == 3:
            for before, after in sub.alternates.items():
                substitution([before], after)
            return
        if kind == 4:
            for first, ligatures in sub.ligatures.items():
                for ligature in ligatures:
                    inputs = [first] + ligature.Component
                    pattern(index, sub_index, "ligature", [], positions(inputs), [])
                    substitution(inputs, [ligature.LigGlyph])
            return
        if kind not in (5, 6, 8):
            raise PartitionError(f"unhandled GSUB lookup type {kind} at {index}")
        fmt = sub.Format
        if kind == 8:
            if fmt != 1:
                raise PartitionError(f"unhandled reverse-chain format {fmt}")
            pattern(index, sub_index, "reverse-chain",
                    [set(c.glyphs) for c in sub.BacktrackCoverage],
                    [set(sub.Coverage.glyphs)],
                    [set(c.glyphs) for c in sub.LookAheadCoverage])
            for before, after in zip(sub.Coverage.glyphs, sub.Substitute, strict=True):
                substitution([before], [after])
            return
        if fmt == 3:
            back = [set(c.glyphs) for c in sub.BacktrackCoverage] if kind == 6 else []
            inputs = [set(c.glyphs) for c in (sub.InputCoverage if kind == 6 else sub.Coverage)]
            ahead = [set(c.glyphs) for c in sub.LookAheadCoverage] if kind == 6 else []
            pattern(index, sub_index, "chain" if kind == 6 else "context",
                    back, inputs, ahead, sub.SubstLookupRecord)
            return
        if fmt == 1:
            sets = sub.ChainSubRuleSet if kind == 6 else sub.SubRuleSet
            if len(sets) != len(sub.Coverage.glyphs):
                raise ValueError("context coverage and rule sets disagree")
            for first, rule_set in zip(sub.Coverage.glyphs, sets, strict=True):
                if rule_set is None:
                    continue
                rules = rule_set.ChainSubRule if kind == 6 else rule_set.SubRule
                for rule in rules:
                    pattern(index, sub_index, "chain" if kind == 6 else "context",
                            positions(rule.Backtrack) if kind == 6 else [],
                            positions([first] + rule.Input),
                            positions(rule.LookAhead) if kind == 6 else [],
                            rule.SubstLookupRecord)
            return
        if fmt == 2:
            sets = sub.ChainSubClassSet if kind == 6 else sub.SubClassSet
            input_def = sub.InputClassDef if kind == 6 else sub.ClassDef
            for first_class, rule_set in enumerate(sets):
                if rule_set is None:
                    continue
                first = set(sub.Coverage.glyphs) & class_members(input_def, first_class)
                rules = rule_set.ChainSubClassRule if kind == 6 else rule_set.SubClassRule
                for rule in rules:
                    pattern(index, sub_index, "chain-class" if kind == 6 else "context-class",
                            [class_members(sub.BacktrackClassDef, c) for c in rule.Backtrack]
                            if kind == 6 else [],
                            [first] + [class_members(input_def, c) for c in rule.Input],
                            [class_members(sub.LookAheadClassDef, c) for c in rule.LookAhead]
                            if kind == 6 else [], rule.SubstLookupRecord)
            return
        raise PartitionError(f"unhandled GSUB type {kind} format {fmt} at {index}")

    def walk(index):
        if index in active:
            raise PartitionError(f"cyclic lookup reference at {index}")
        if index in visited:
            return
        if not 0 <= index < len(lookups):
            raise ValueError(f"lookup index {index} is outside LookupList")
        active.add(index)
        lookup = lookups[index]
        for sub_index, sub in enumerate(lookup.SubTable):
            inspect(index, sub_index, lookup.LookupType, sub)
        lookup_evidence.append({"lookup": index, "type": lookup.LookupType,
                                "subtable_count": len(lookup.SubTable)})
        active.remove(index)
        visited.add(index)

    for index in roots:
        walk(index)
    # Trace unencoded intermediate glyphs back to possible input characters.
    # A calt context can refer to the vertical form of an encoded character.
    vertical = {index for record in table.FeatureList.FeatureRecord
                if record.FeatureTag in ('vert', 'vrt2', 'vkna') for index in record.Feature.LookupListIndex}
    for index in sorted(vertical - visited):
        if not 0 <= index < len(lookups):
            raise ValueError(f'vertical lookup index {index} is outside LookupList')
        lookup = lookups[index]
        for subtable in lookup.SubTable:
            kind = lookup.LookupType
            if kind == 7:
                kind, subtable = subtable.ExtensionLookupType, subtable.ExtSubTable
            if kind == 1:
                for before, after in subtable.mapping.items():
                    substitution([before], [after])
    changed = True
    while changed:
        changed = False
        for inputs, outputs in substitutions:
            inherited = set().union(*(origins.get(g, set()) for g in inputs))
            for glyph in outputs:
                before = origins.setdefault(glyph, set())
                if not inherited <= before:
                    before.update(inherited)
                    changed = True
    points, context_glyphs, evidence = set(), set(), []
    for record in patterns:
        glyphs = set().union(*(record[part][i] for part in ("backtrack", "input", "lookahead")
                              for i in range(len(record[part]))))
        unresolved = {glyph for glyph in glyphs if not origins.get(glyph)}
        if unresolved:
            raise PartitionError(f"context glyphs have no Unicode origin: {sorted(unresolved)}")
        characters = set().union(*(origins[g] for g in glyphs))
        context_glyphs.update(glyphs)
        points.update(characters)
        evidence.append({**{k: v for k, v in record.items()
                            if k not in ("backtrack", "input", "lookahead")},
                         **{part: [sorted(g) for g in record[part]]
                            for part in ("backtrack", "input", "lookahead")},
                         "codepoints": sorted(characters)})
    return {"feature": "calt", "root_lookups": roots,
            "lookups": sorted(lookup_evidence, key=lambda item: item["lookup"]),
            "pattern_count": len(patterns), "codepoints": sorted(points),
            "characters": "".join(chr(c) for c in sorted(points)),
            "unencoded_context_glyphs": sorted(context_glyphs - direct.keys()),
            "variation_sequences": sorted(variations, key=lambda item: (item["base"], item["selector"])),
            "patterns": evidence,
            "sources": ["https://learn.microsoft.com/en-us/typography/opentype/spec/gsub",
                        "https://www.w3.org/TR/css-fonts-4/#composite-fonts",
                        "https://www.w3.org/TR/css-text-4/#boundary-shaping"]}


def context_codepoints(font):
    """Return the conservative Unicode dependency set for the font's calt rules."""
    return set(analyze_context_dependencies(font)["codepoints"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fonts", type=Path, nargs="+")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = []
    for path in args.fonts:
        with TTFont(path) as font:
            result.append({"font": path.name,
                           "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                           **analyze_context_dependencies(font)})
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()

"""Conservative, read-only audit of OpenType dependencies before Han splitting.

This is verification code, not an assumption that any font with calt is safe.
Only Hangul tone marks may depend on the separate Hangul face. Unsupported
structures deliberately reject splitting so the caller can retain the full face.
"""
from __future__ import annotations

import hashlib
import json

from fontTools.unicodedata import script


class UnsupportedSplitProfile(ValueError):
    pass


def audit_split_profile(font, context_points, core_points=None, *, tone_group=()):
    cmap = font.getBestCmap()
    if not cmap:
        raise ValueError("Unicode cmap is missing")
    for tag in ("fvar", "kern", "morx", "mort", "kerx", "Silf"):
        if tag in font:
            raise UnsupportedSplitProfile(f"unaudited alternate/variable shaping table: {tag}")
    glyphs = set(font.getGlyphOrder())
    origins = {}
    for point, glyph in cmap.items():
        origins.setdefault(glyph, set()).add(point)
    uvs = []
    for table in font["cmap"].tables:
        if table.format != 14:
            continue
        for selector, sequences in table.uvsDict.items():
            for base, glyph in sequences:
                glyph = glyph or cmap.get(base)
                if glyph is None:
                    raise ValueError("UVS has no default or explicit glyph")
                origins.setdefault(glyph, set()).add(base)
                uvs.append((base, selector, glyph))
    if core_points is None:
        core = {point for point in cmap if script(chr(point)) != "Hani"}
        core.update(context_points)
        core.update(base for base, _, _ in uvs)
    else:
        core = set(core_points)
    unary_edges, dependencies, structures = [], [], []

    def dependent(label, participating):
        participating = set(participating)
        if not participating:
            raise UnsupportedSplitProfile(label + ": empty dependency")
        dependencies.append((label, participating))

    def value_nonzero(value):
        if value is None:
            return False
        # Device/variation adjustments are outside this audited static profile.
        for name, item in vars(value).items():
            if name.endswith("Device") and item is not None:
                raise UnsupportedSplitProfile("device/variation positioning requires audit")
        return any(item for name, item in vars(value).items() if not name.endswith("Device"))

    def members(definition, class_id):
        entries = definition.classDefs
        return (glyphs - {g for g, c in entries.items() if c != 0}) if class_id == 0 else {
            g for g, c in entries.items() if c == class_id}

    def inspect_gsub(index, kind, sub, label):
        if kind == 7:
            if sub.Format != 1 or sub.ExtensionLookupType == 7:
                raise UnsupportedSplitProfile(label + ": invalid ExtensionSubst")
            return inspect_gsub(index, sub.ExtensionLookupType, sub.ExtSubTable, label + "/extension")
        if kind in (1, 2):
            for before, after in sub.mapping.items():
                unary_edges.append(({before}, {after} if kind == 1 else set(after)))
            return
        if kind == 3:
            for before, after in sub.alternates.items():
                unary_edges.append(({before}, set(after)))
            return
        if kind == 4:
            for first, values in sub.ligatures.items():
                for item in values:
                    participating = {first, *item.Component}
                    dependent(label + "/ligature", participating)
                    unary_edges.append((participating, {item.LigGlyph}))
            return
        if kind in (5, 6) and sub.Format in (1, 2, 3):
            nested = []

            def contextual(back, inputs, ahead, records):
                groups = back + inputs + ahead
                if not inputs or any(not group for group in groups):
                    raise ValueError(label + ": malformed contextual coverage")
                dependent(label + "/context", set().union(*groups))
                for record in records:
                    if not 0 <= record.SequenceIndex < len(inputs):
                        raise ValueError(label + ": invalid sequence index")
                    nested.append(record.LookupListIndex)

            if sub.Format == 3:
                contextual([set(c.glyphs) for c in sub.BacktrackCoverage] if kind == 6 else [],
                           [set(c.glyphs) for c in (sub.InputCoverage if kind == 6 else sub.Coverage)],
                           [set(c.glyphs) for c in sub.LookAheadCoverage] if kind == 6 else [],
                           sub.SubstLookupRecord)
            elif sub.Format == 1:
                rule_sets = sub.ChainSubRuleSet if kind == 6 else sub.SubRuleSet
                if len(rule_sets) != len(sub.Coverage.glyphs):
                    raise ValueError(label + ": contextual rule-set mismatch")
                for first, rule_set in zip(sub.Coverage.glyphs, rule_sets):
                    if rule_set is None:
                        continue
                    for rule in (rule_set.ChainSubRule if kind == 6 else rule_set.SubRule):
                        contextual([{g} for g in rule.Backtrack] if kind == 6 else [],
                                   [{first}] + [{g} for g in rule.Input],
                                   [{g} for g in rule.LookAhead] if kind == 6 else [],
                                   rule.SubstLookupRecord)
            else:
                rule_sets = sub.ChainSubClassSet if kind == 6 else sub.SubClassSet
                definition = sub.InputClassDef if kind == 6 else sub.ClassDef
                for first_class, rule_set in enumerate(rule_sets):
                    if rule_set is None:
                        continue
                    first = set(sub.Coverage.glyphs) & members(definition, first_class)
                    for rule in (rule_set.ChainSubClassRule if kind == 6 else rule_set.SubClassRule):
                        contextual([members(sub.BacktrackClassDef, c) for c in rule.Backtrack]
                                   if kind == 6 else [],
                                   [first] + [members(definition, c) for c in rule.Input],
                                   [members(sub.LookAheadClassDef, c) for c in rule.LookAhead]
                                   if kind == 6 else [], rule.SubstLookupRecord)
            return nested
        raise UnsupportedSplitProfile(label + f": unaudited GSUB type {kind}, format {getattr(sub, 'Format', None)}")

    def inspect_gpos(kind, sub, label):
        if kind == 9:
            if sub.Format != 1 or sub.ExtensionLookupType == 9:
                raise UnsupportedSplitProfile(label + ": invalid ExtensionPos")
            return inspect_gpos(sub.ExtensionLookupType, sub.ExtSubTable, label + "/extension")
        if kind == 1 and sub.Format in (1, 2):
            values = [sub.Value] if sub.Format == 1 else sub.Value
            for value in values:
                value_nonzero(value)
            return
        if kind == 2 and sub.Format == 1:
            if len(sub.Coverage.glyphs) != len(sub.PairSet):
                raise ValueError(label + ": pair coverage mismatch")
            for first, pairset in zip(sub.Coverage.glyphs, sub.PairSet):
                for pair in pairset.PairValueRecord:
                    first_value, second_value = value_nonzero(pair.Value1), value_nonzero(pair.Value2)
                    if first_value or second_value:
                        dependent(label + "/pair", {first, pair.SecondGlyph})
            return
        if kind == 2 and sub.Format == 2:
            coverage = set(sub.Coverage.glyphs)
            for first_class, row in enumerate(sub.Class1Record):
                first = coverage & members(sub.ClassDef1, first_class)
                for second_class, pair in enumerate(row.Class2Record):
                    first_value, second_value = value_nonzero(pair.Value1), value_nonzero(pair.Value2)
                    if first_value or second_value:
                        second = members(sub.ClassDef2, second_class)
                        if first and second:
                            dependent(label + "/class-pair", first | second)
            return
        if kind == 4 and sub.Format == 1:
            dependent(label + "/mark-base", set(sub.MarkCoverage.glyphs) | set(sub.BaseCoverage.glyphs))
            return
        if kind == 6 and sub.Format == 1:
            dependent(label + "/mark-mark", set(sub.Mark1Coverage.glyphs) | set(sub.Mark2Coverage.glyphs))
            return
        raise UnsupportedSplitProfile(label + f": unaudited GPOS type {kind}, format {getattr(sub, 'Format', None)}")

    for tag in ("GSUB", "GPOS"):
        if tag not in font:
            continue
        table = font[tag].table
        if getattr(table, "FeatureVariations", None) is not None:
            raise UnsupportedSplitProfile(tag + " FeatureVariations require audit")
        lookups = table.LookupList.Lookup
        nested_graph = {}
        records = []
        for index, lookup in enumerate(lookups):
            flags = lookup.LookupFlag & ~0x000F
            if flags:
                # A static mark-to-mark lookup may select a GDEF attachment
                # class. Its two coverage sets are still checked as a unit.
                attachment = (getattr(font['GDEF'].table, 'MarkAttachClassDef', None) if 'GDEF' in font else None)
                if (tag != 'GPOS' or lookup.LookupType != 6 or flags & 0x00FF
                        or attachment is None or flags >> 8 not in attachment.classDefs.values()):
                    raise UnsupportedSplitProfile(f"{tag}/{index}: mark attachment/filtering flags require audit")
            subtables = []
            nested_graph[index] = []
            for n, sub in enumerate(lookup.SubTable):
                label = f"{tag}/{index}/{n}"
                if tag == "GSUB":
                    nested_graph[index].extend(inspect_gsub(index, lookup.LookupType, sub, label) or [])
                else:
                    inspect_gpos(lookup.LookupType, sub, label)
                subtables.append({"format": getattr(sub, "Format", None),
                                  "extension_type": getattr(sub, "ExtensionLookupType", None)})
            records.append({"type": lookup.LookupType, "flags": lookup.LookupFlag, "subtables": subtables})
        active, done = set(), set()

        def visit(index):
            if not 0 <= index < len(lookups):
                raise ValueError(tag + ": invalid nested lookup index")
            if index in active:
                raise UnsupportedSplitProfile(tag + ": cyclic nested lookups")
            if index in done:
                return
            active.add(index)
            for child in nested_graph[index]:
                visit(child)
            active.remove(index)
            done.add(index)

        for index in nested_graph:
            visit(index)
        features = [{"tag": r.FeatureTag, "lookups": list(r.Feature.LookupListIndex)}
                    for r in table.FeatureList.FeatureRecord]
        if any(not 0 <= i < len(lookups) for r in features for i in r["lookups"]):
            raise ValueError(tag + ": invalid feature lookup index")
        structures.append({"table": tag, "features": features, "lookups": records})

    # Trace every encoded origin through every GSUB feature, not only calt.
    for _ in range(len(glyphs) + 1):
        changed = False
        for inputs, outputs in unary_edges:
            points = set().union(*(origins.get(g, set()) for g in inputs))
            for glyph in outputs:
                before = origins.setdefault(glyph, set())
                if not points <= before:
                    before.update(points)
                    changed = True
        if not changed:
            break
    else:
        raise UnsupportedSplitProfile("glyph origin closure did not converge")
    evidence, issues = [], []
    for label, participating in dependencies:
        unresolved = sorted(g for g in participating if not origins.get(g))
        points = set().union(*(origins.get(g, set()) for g in participating))
        outside = sorted(points - core)
        record = {"label": label, "codepoints": sorted(points), "outside_core": outside,
                  "unresolved_glyphs": unresolved}
        evidence.append(record)
        tones = {0x302E, 0x302F}
        if (outside and not unresolved and label.startswith("GSUB/") and label.endswith("/context")
                and points & tones and points - tones == set(outside)
                and all(0xAC00 <= cp <= 0xD7A3 for cp in outside)
                and points.issubset(tone_group)):
            record["physical_group"] = "hangul"
        elif unresolved or outside:
            issues.append(record)
    if "GDEF" in font:
        table = font["GDEF"].table
        if getattr(table, "VarStore", None) is not None:
            raise UnsupportedSplitProfile("GDEF VarStore requires audit")
        definition = getattr(table, "GlyphClassDef", None)
        if definition:
            for glyph, kind in definition.classDefs.items():
                if kind == 3 and not origins.get(glyph, set()) <= core:
                    issues.append({"label": "GDEF/non-core-mark", "glyph": glyph})
    profile = {"structures": structures, "core_codepoints": sorted(core), "dependencies": evidence}
    signature = hashlib.sha256(json.dumps(profile, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"safe_for_declared_features": not issues, "issues": issues, "profile_sha256": signature,
            "core_count": len(core), "core_codepoints": sorted(core), "context_count": len(set(context_points)),
            "uvs_count": len(uvs), "dependency_count": len(evidence), "profile": profile,
            "limitations": ["HarfBuzz and browser testing remain required; this is a structural dependency audit.",
                            "Cross-resource Han plus combining-mark grapheme clusters need explicit browser validation."]}


def require_safe_split(font, context_points, core_points=None, *, tone_group=()):
    result = audit_split_profile(font, context_points, core_points, tone_group=tone_group)
    if not result["safe_for_declared_features"]:
        labels = sorted({item["label"] for item in result["issues"]})
        raise UnsupportedSplitProfile("multi-glyph dependencies leave the physical core: " + ", ".join(labels))
    return result

"""Disposable Regular intermediate-width study; not a release-font build step.

Compress Latin letters, figures, and punctuation horizontally. A horizontal
outline expansion compensates vertical-stem weight. A scale-dependent vertical stretch
before stroking limits vertical expansion to less than 0.5 font units. This is
a geometric trial; counter shapes, corners, and spacing require visual review.
Both output fonts are unhinted for a consistent comparison. No width axis is added.
"""
import copy
import json
import sys
import unicodedata
from pathlib import Path

import pathops
from fontTools.ttLib import TTFont
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen

SCALES = (0.95,)
Y_STRETCH = 16
LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzıȷ'
FIGURES = '0123456789'
PUNCTUATION = '.,:;!?-–—()[]{}“”‘’"\'…/\\%&@#*+=<>'


def path_of(font, name):
    gs = font.getGlyphSet()
    p = pathops.Path()
    gs[name].draw(p.getPen(glyphSet=gs))
    return p


def stem_at_baseline(font, name):
    g = font['glyf'][name]
    points, _, _ = g.getCoordinates(font['glyf'])
    xs = sorted({x for x, y in points if y == 0})
    if len(xs) < 2:
        raise ValueError(f'Cannot measure baseline stem of {name}')
    return xs[1] - xs[0]


def condensed_path(p, stem, scale):
    correction = (1 - scale) * stem
    stretch = max(1, Y_STRETCH * (1 - scale) / 0.15, correction / 0.8)
    q = pathops.Path()
    p.draw(TransformPen(q.getPen(),
                        (scale, 0, 0, stretch, correction / 2, 0)))
    edge = pathops.Path()
    q.draw(edge.getPen())
    edge.stroke(correction, pathops.LineCap.BUTT_CAP,
                pathops.LineJoin.ROUND_JOIN, 4)
    edge.convertConicsToQuads(0.1)
    expanded = pathops.op(q, edge, pathops.PathOp.UNION)
    out = pathops.Path()
    expanded.draw(TransformPen(out.getPen(), (1, 0, 0, 1 / stretch, 0, 0)))
    return out, correction


def fit_ligature_stems(font, name, scale, stem):
    """Compress gaps while retaining baseline stem widths and source contours."""
    import bisect
    glyph = copy.deepcopy(font['glyf'][name])
    if glyph.isComposite():
        raise ValueError('Ligature stem fitting requires a simple outline')
    points = glyph.coordinates
    edges = sorted({x for x, y in points if y == 0})
    if not edges or len(edges) % 2:
        raise ValueError('Ligature baseline does not identify paired stem edges')
    correction = (1 - scale) * stem
    knots = []
    for left, right in zip(edges[::2], edges[1::2]):
        half = (right - left) * (1 - scale) / 2
        knots.extend(((left, correction / 2 - half),
                      (right, correction / 2 + half)))
    shear = 0.1587 if font['post'].italicAngle else 0
    for i, (x, y) in enumerate(points):
        position = x - shear * y
        index = bisect.bisect_right([k[0] for k in knots], position)
        if index == 0:
            delta = knots[0][1]
        elif index == len(knots):
            delta = knots[-1][1]
        else:
            a, b = knots[index - 1], knots[index]
            delta = a[1] + (b[1] - a[1]) * (position - a[0]) / (b[0] - a[0])
        points[i] = (round(x * scale + delta), y)
    return glyph, correction


def unhint(font):
    for name in font.getGlyphOrder():
        font['glyf'][name].removeHinting()
    for tag in ('fpgm', 'prep', 'cvt ', 'hdmx', 'LTSH', 'VDMX'):
        if tag in font:
            del font[tag]


def label(font, family, postscript):
    for record in font['name'].names:
        value = {1: family, 2: 'Regular', 3: postscript,
                 4: family + ' Regular', 6: postscript, 16: family, 17: 'Regular'}.get(record.nameID)
        if value is not None:
            record.string = value.encode(record.getEncoding())


def place_latin_accents(control, trial, changed, scale, stem):
    """Follow changed Latin bases through mark composites and GPOS base anchors."""
    marks = {}
    latin = {name for cp, name in control.getBestCmap().items()
             if 'LATIN' in unicodedata.name(chr(cp), '')}
    latin.add('i.loclTRK')
    for lookup in control['GPOS'].table.LookupList.Lookup:
        for subtable in lookup.SubTable:
            kind = lookup.LookupType
            if kind == 9:
                kind, subtable = subtable.ExtensionLookupType, subtable.ExtSubTable
            if kind != 4:
                continue
            for name, record in zip(subtable.MarkCoverage.glyphs, subtable.MarkArray.MarkRecord):
                marks.setdefault(name, (record.MarkAnchor.XCoordinate, record.MarkAnchor.YCoordinate))
    # Stacked Latin marks have dedicated composite helpers without GPOS entries.
    for name in control.getGlyphOrder():
        if name.endswith('.mark.latin_gaps'):
            glyph = control['glyf'][name]
            glyph.recalcBounds(control['glyf'])
            marks.setdefault(name, ((glyph.xMin + glyph.xMax) / 2, 0))
    correction = (1 - scale) * stem
    added = []
    progress = True
    while progress:
        progress = False
        for name in control.getGlyphOrder():
            if name in changed or name not in latin:
                continue
            original = control['glyf'][name]
            if not original.isComposite() or len(original.components) < 2:
                continue
            base, *accents = original.components
            if base.glyphName not in changed or any(c.glyphName not in marks for c in accents):
                continue
            if any(hasattr(c, 'transform') for c in original.components):
                continue
            glyph = trial['glyf'][name]
            glyph.components[0].x = round(base.x * scale)
            for component, source in zip(glyph.components[1:], accents):
                anchor_x, _ = marks[source.glyphName]
                component.x = round((source.x + anchor_x) * scale + correction / 2 - anchor_x)
            glyph.recalcBounds(trial['glyf'])
            advance = round(control['hmtx'][name][0] * scale + correction)
            trial['hmtx'][name] = (advance, glyph.xMin)
            changed.add(name)
            added.append(name)
            progress = True
    for lookup in trial['GPOS'].table.LookupList.Lookup:
        for subtable in lookup.SubTable:
            kind = lookup.LookupType
            if kind == 9:
                kind, subtable = subtable.ExtensionLookupType, subtable.ExtSubTable
            if kind != 4:
                continue
            for name, record in zip(subtable.BaseCoverage.glyphs, subtable.BaseArray.BaseRecord):
                if name in changed:
                    for anchor in record.BaseAnchor:
                        if anchor is not None:
                            anchor.XCoordinate = round(anchor.XCoordinate * scale + correction / 2)
    return added


def preserve_unadjusted_composites(control, trial, changed):
    """Retain original outlines for composites outside the adjusted Latin set."""
    dependency = {}
    clones = {}

    def affected(name):
        if name in dependency:
            return dependency[name]
        glyph = control['glyf'][name]
        result = name in changed or (glyph.isComposite() and any(affected(c.glyphName) for c in glyph.components))
        dependency[name] = result
        return result

    def original_copy(name):
        if name in clones:
            return clones[name]
        target = name + '.widthcontrol'
        if target in trial.getGlyphOrder():
            raise ValueError(f'Control glyph collision: {target}')
        glyph = copy.deepcopy(control['glyf'][name])
        if glyph.isComposite():
            for component in glyph.components:
                if affected(component.glyphName):
                    component.glyphName = original_copy(component.glyphName)
        order = list(trial.getGlyphOrder())
        trial['glyf'][target] = glyph
        trial['hmtx'][target] = control['hmtx'][name]
        trial.setGlyphOrder(order + [target])
        clones[name] = target
        return target

    protected = []
    for name in control.getGlyphOrder():
        if name in changed or not control['glyf'][name].isComposite():
            continue
        glyph = copy.deepcopy(control['glyf'][name])
        touched = False
        for component in glyph.components:
            if affected(component.glyphName):
                component.glyphName = original_copy(component.glyphName)
                touched = True
        if touched:
            trial['glyf'][name] = glyph
            trial['hmtx'][name] = control['hmtx'][name]
            glyph.recalcBounds(trial['glyf'])
            protected.append(name)
    order = trial.getGlyphOrder()
    if len(order) != len(set(order)) or len(order) != len(trial['glyf'].glyphs):
        raise ValueError('Control components produced an inconsistent glyph order')
    return protected


def latin_ligatures(font):
    """Collect the existing standard ligature outputs for the Latin trial."""
    table = font['GSUB'].table
    indices = {i for record in table.FeatureList.FeatureRecord if record.FeatureTag == 'liga'
               for i in record.Feature.LookupListIndex}
    outputs = set()
    for index in sorted(indices):
        lookup = table.LookupList.Lookup[index]
        for subtable in lookup.SubTable:
            kind = lookup.LookupType
            if kind == 7:
                kind, subtable = subtable.ExtensionLookupType, subtable.ExtSubTable
            if kind == 4:
                outputs.update(lig.LigGlyph for items in subtable.ligatures.values() for lig in items)
    return sorted(outputs)


def refine_kerning(control, trial, changed, scale):
    """Append advance corrections only for pairs inside the adjusted glyph set."""
    from fontTools.otlLib.builder import buildPairPosGlyphs, buildLookup
    from fontTools.ttLib.tables.otBase import ValueRecord
    table = control['GPOS'].table
    indices = sorted({i for record in table.FeatureList.FeatureRecord if record.FeatureTag == 'kern'
                      for i in record.Feature.LookupListIndex})
    lookups = []
    for index in indices:
        subtables = []
        for subtable in table.LookupList.Lookup[index].SubTable:
            kind = table.LookupList.Lookup[index].LookupType
            if kind == 9:
                kind, subtable = subtable.ExtensionLookupType, subtable.ExtSubTable
            if kind != 2:
                raise ValueError('Width trial requires pair-positioning kern lookups')
            if subtable.ValueFormat1 & ~4 or subtable.ValueFormat2:
                raise ValueError('Width trial requires XAdvance-only kerning')
            if subtable.Format == 1:
                pairs = {left: {record.SecondGlyph: record for record in pairset.PairValueRecord}
                         for left, pairset in zip(subtable.Coverage.glyphs, subtable.PairSet)}
                subtables.append((1, pairs))
            else:
                subtables.append((2, (set(subtable.Coverage.glyphs), subtable)))
        lookups.append(subtables)
    def advance(left, right):
        total = 0
        for subtables in lookups:
            for kind, data in subtables:
                if kind == 1:
                    record = data.get(left, {}).get(right)
                    if record is None:
                        continue
                else:
                    coverage, subtable = data
                    if left not in coverage:
                        continue
                    first = subtable.ClassDef1.classDefs.get(left, 0)
                    second = subtable.ClassDef2.classDefs.get(right, 0)
                    record = subtable.Class1Record[first].Class2Record[second]
                total += getattr(record.Value1, 'XAdvance', 0) if record.Value1 else 0
                break
        return total
    pairs = {}
    for left in sorted(changed):
        for right in sorted(changed):
            original = advance(left, right)
            delta = round(original * scale) - original
            if delta:
                value = ValueRecord()
                value.XAdvance = delta
                pairs[left, right] = (value, None)
    if pairs:
        target = trial['GPOS'].table
        index = len(target.LookupList.Lookup)
        target.LookupList.Lookup.append(buildLookup(buildPairPosGlyphs(pairs, trial.getReverseGlyphMap()), flags=8, table='GPOS'))
        target.LookupList.LookupCount = len(target.LookupList.Lookup)
        for record in target.FeatureList.FeatureRecord:
            if record.FeatureTag == 'kern':
                record.Feature.LookupListIndex.append(index)
                record.Feature.LookupCount = len(record.Feature.LookupListIndex)
    return len(pairs)


def build_trial(control, scale, stems):
    trial = copy.deepcopy(control)
    cmap = trial.getBestCmap()
    report = {'scale': scale, 'vertical_stretch': max(1, Y_STRETCH * (1 - scale) / 0.15),
              'stems': stems, 'glyphs': []}
    seen = set()
    inputs = [(char, cmap.get(ord(char)), stems['capital'] if char.isupper() else stems['figure'] if char in FIGURES else stems['lowercase'])
              for char in LETTERS + FIGURES + PUNCTUATION]
    ligatures = set(latin_ligatures(control))
    inputs += [(name, name, stems['lowercase']) for name in sorted(ligatures)]
    for char, name, stem in inputs:
        if name is None:
            raise ValueError(f'Missing trial input U+{ord(char):04X}')
        if name in seen:
            continue
        seen.add(name)
        p = path_of(control, name)
        q, correction = condensed_path(p, stem, scale)
        compensation = 1.0
        if name in ligatures and len(list(q.contours)) != len(list(p.contours)):
            compensation = 0.0
        construction = 'outline expansion'
        if name in ligatures and compensation < 1:
            glyph, correction = fit_ligature_stems(control, name, scale, stem)
            compensation = 1.0
            construction = 'baseline stem fitting'
        else:
            pen = TTGlyphPen(None)
            q.draw(Cu2QuPen(pen, 1.0, reverse_direction=True))
            glyph = pen.glyph(dropImpliedOnCurves=True)
        trial['glyf'][name] = glyph
        glyph.recalcBounds(trial['glyf'])
        original = control['glyf'][name]
        if glyph.numberOfContours != len(list(p.contours)):
            raise ValueError(f'{scale} {name}: expansion changed contour count')
        if (glyph.yMin, glyph.yMax) != (original.yMin, original.yMax):
            raise ValueError(f'{scale} {name}: expansion changed integer vertical bounds')
        advance = round(control['hmtx'][name][0] * scale + correction)
        trial['hmtx'][name] = (advance, glyph.xMin)
        report['glyphs'].append({'character': char, 'glyph': name,
                                'advance_before': control['hmtx'][name][0],
                                'advance_after': advance,
                                'stem_compensation': compensation,
                                'construction': construction,
                                'vertical_stretch_used': 1 if construction == 'baseline stem fitting' else max(1, Y_STRETCH * (1 - scale) / 0.15, correction / 0.8)})
    adjusted = set(seen)
    report['accented_composites'] = place_latin_accents(control, trial, adjusted, scale, stems['lowercase'])
    missing = []
    for cp, name in cmap.items():
        decomposition = unicodedata.normalize('NFD', chr(cp))
        if (len(decomposition) > 1 and decomposition[0] in LETTERS
                and all(unicodedata.combining(ch) for ch in decomposition[1:])
                and name not in adjusted):
            missing.append(name)
    if missing:
        raise ValueError(f'Unadjusted canonical Latin accents: {missing}')
    report['protected_composites'] = preserve_unadjusted_composites(control, trial, adjusted)
    # Word spaces follow the selected width without ink expansion.
    report['spaces'] = []
    for name in sorted({cmap[cp] for cp in (0x20, 0xA0) if cp in cmap}):
        advance, bearing = control['hmtx'][name]
        trial['hmtx'][name] = (round(advance * scale), bearing)
        report['spaces'].append({'glyph': name, 'advance_before': advance,
                                 'advance_after': trial['hmtx'][name][0]})
    report['vertical_stretch'] = max(g['vertical_stretch_used'] for g in report['glyphs'])
    report['kern_corrections'] = refine_kerning(control, trial, adjusted, scale)
    trial['OS/2'].usWidthClass = 5 if scale >= 0.95 else 4 if scale >= 0.875 else 3
    code = round(scale * 1000)
    label(trial, f'Torchlette Sans Width {code} Trial', f'TorchletteSans-Width{code}Trial')
    return trial, report


def main(source, output, style="Regular"):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    control = TTFont(source)
    unhint(control)
    cmap = control.getBestCmap()
    zero = sorted((c.bounds for c in path_of(control, cmap[ord('0')]).contours),
                  key=lambda b: b[0])
    stems = {'capital': stem_at_baseline(control, cmap[ord('H')]),
             'lowercase': stem_at_baseline(control, cmap[ord('l')]),
             'figure': zero[1][0] - zero[0][0]}
    label(control, f'Torchlette Sans {style} Width Control', f'TorchletteSans-{style}WidthControl')
    control_name = f'TorchletteSans-{style}-Control.ttf'
    control.save(output / control_name)
    manifest = [{'scale': 1.0, 'file': control_name}]
    for scale in SCALES:
        trial, report = build_trial(control, scale, stems)
        code = round(scale * 1000)
        name = f'TorchletteSans-{style}-Width{code}.ttf'
        label(trial, f'Torchlette Sans {style} Width {code} Trial', f'TorchletteSans-{style}Width{code}Trial')
        trial.save(output / name)
        (output / f'width{code}.json').write_text(json.dumps(report, indent=2) + '\n')
        manifest.append({'scale': scale, 'file': name})
        print(code, json.dumps(stems), len(report['glyphs']), 'trial glyphs')
    (output / 'range.json').write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4):
        raise SystemExit('usage: width_trial.py SOURCE.ttf NEW_OUTPUT_DIRECTORY [STYLE]')
    main(*sys.argv[1:])

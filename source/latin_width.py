"""Opt-in Latin width preparation from finished style outlines.

The default build does not apply this transform. Generated-capital scope and
variable-font correspondence require review before production use.
"""
import copy
import unicodedata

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


def condensed_flat_accent(font, name, scale, stem):
    """Separate exact base contours from a flattened small-cap accent."""
    if not name.endswith('.sc'):
        return None
    cmap = font.getBestCmap()
    codepoints = [cp for cp, glyph in cmap.items() if glyph + '.sc' == name]
    original = list(path_of(font, name).contours)
    for cp in codepoints:
        decomposition = unicodedata.normalize('NFD', chr(cp))
        for stop in range(len(decomposition) - 1, 0, -1):
            prefix = unicodedata.normalize('NFC', decomposition[:stop])
            if len(prefix) != 1 or ord(prefix) not in cmap:
                continue
            base = cmap[ord(prefix)] + '.sc'
            if base == name or base not in font['glyf']:
                continue
            remaining = list(original)
            base_path = path_of(font, base)
            for contour in base_path.contours:
                signature = repr(list(contour))
                index = next((i for i, item in enumerate(remaining)
                              if repr(list(item)) == signature), None)
                if index is None:
                    break
                remaining.pop(index)
            else:
                if not remaining:
                    continue
                result, correction = condensed_path(base_path, stem, scale)
                for contour in remaining:
                    left, _, right, _ = contour.bounds
                    shift = ((left + right) / 2) * (scale - 1) + correction / 2
                    contour.draw(TransformPen(result.getPen(), (1, 0, 0, 1, shift, 0)))
                return result, correction
    return None


def fit_dot_spacing(font, name, scale, stem):
    """Move dot centres horizontally without changing their source outlines."""
    glyph = copy.deepcopy(font['glyf'][name])
    if glyph.isComposite():
        from fontTools.pens.recordingPen import DecomposingRecordingPen
        source = DecomposingRecordingPen(font.getGlyphSet())
        font.getGlyphSet()[name].draw(source)
        pen = TTGlyphPen(None)
        source.replay(pen)
        glyph = pen.glyph()
    correction = (1 - scale) * stem
    start = 0
    for end in glyph.endPtsOfContours:
        xs = [glyph.coordinates[i][0] for i in range(start, end + 1)]
        centre = (min(xs) + max(xs)) / 2
        shift = round(centre * (scale - 1) + correction / 2)
        for i in range(start, end + 1):
            x, y = glyph.coordinates[i]
            glyph.coordinates[i] = (x + shift, y)
        start = end + 1
    return glyph, correction


def fit_baseline_stems(font, name, scale, stem):
    """Compress gaps while retaining baseline stem widths and source contours."""
    import bisect
    glyph = copy.deepcopy(font['glyf'][name])
    if glyph.isComposite():
        from fontTools.pens.recordingPen import DecomposingRecordingPen
        source = DecomposingRecordingPen(font.getGlyphSet())
        font.getGlyphSet()[name].draw(source)
        pen = TTGlyphPen(None)
        source.replay(pen)
        glyph = pen.glyph()
    points = glyph.coordinates
    shear = 0.1587 if font['post'].italicAngle else 0
    edges = sorted({x for x, y in points if y == 0})
    if not edges or len(edges) % 2:
        upright = pathops.Path()
        path_of(font, name).draw(TransformPen(upright.getPen(), (1, 0, -shear, 1, 0, 0)))
        contours = sorted(upright.contours, key=lambda c: abs(c.area), reverse=True)
        outer = contours[0].bounds
        counters = [c.bounds for c in contours[1:]
                    if outer[0] < c.bounds[0] < c.bounds[2] < outer[2]
                    and outer[1] < c.bounds[1] < c.bounds[3] < outer[3]]
        if len(counters) != 1:
            raise ValueError(f'{name}: cannot identify a single enclosed counter')
        inner = counters[0]
        edges = [outer[0], inner[0], inner[2], outer[2]]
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


def place_latin_accents(control, trial, changed, scale, stem, corrections, extra_names=()):
    """Follow changed Latin bases through mark composites and GPOS base anchors."""
    marks = {}
    latin = {name for cp, name in control.getBestCmap().items()
             if 'LATIN' in unicodedata.name(chr(cp), '')}
    latin.add('i.loclTRK')
    latin.update(extra_names)
    latin.update(n + '.sc' for n in list(latin) if n + '.sc' in control['glyf'])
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
        if name.endswith(('.mark.latin_gaps', '.latin_gaps.mark')):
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
            if not original.isComposite() or not original.components:
                continue
            base, *accents = original.components
            if base.glyphName not in changed or any(c.glyphName not in marks for c in accents):
                continue
            if any(hasattr(c, 'transform') for c in original.components):
                continue
            correction = corrections.get(base.glyphName, (1 - scale) * stem)
            corrections[name] = correction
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
                    correction = corrections.get(name, (1 - scale) * stem)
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


TEXT_FEATURES = frozenset(('smcp', 'c2sc', 'pcap', 'c2pc', 'case', 'salt',
                           'ss04', 'ss05', 'ss06', 'ss07', 'ss08',
                           'ss17', 'ss18', 'ss19', 'onum', 'pnum', 'tnum',
                           'zero', 'sups', 'subs', 'sinf', 'numr', 'dnom', 'locl'))
SMALL_TEXT_FEATURES = frozenset(('sups', 'subs', 'sinf', 'numr', 'dnom'))


def nested_lookup_indices(table, initial):
    indices = set(initial)
    pending = list(initial)
    while pending:
        index = pending.pop()
        stack = [table.LookupList.Lookup[index]]
        seen = set()
        while stack:
            obj = stack.pop()
            if id(obj) in seen:
                continue
            seen.add(id(obj))
            if hasattr(obj, 'LookupListIndex'):
                target = obj.LookupListIndex
                if isinstance(target, int) and target not in indices:
                    indices.add(target)
                    pending.append(target)
            if isinstance(obj, (list, tuple)):
                stack.extend(obj)
            elif hasattr(obj, '__dict__'):
                stack.extend(obj.__dict__.values())
    return sorted(indices)


def text_feature_stems(font, seeds):
    """Resolve explicitly selected text substitutions and their stem scale."""
    stems = dict(seeds)
    table = font['GSUB'].table
    progress = True
    while progress:
        progress = False
        for record in table.FeatureList.FeatureRecord:
            tag = record.FeatureTag
            if tag not in TEXT_FEATURES:
                continue
            for index in nested_lookup_indices(table, record.Feature.LookupListIndex):
                lookup = table.LookupList.Lookup[index]
                for sub in lookup.SubTable:
                    kind = lookup.LookupType
                    if kind == 7:
                        kind, sub = sub.ExtensionLookupType, sub.ExtSubTable
                    mapping = getattr(sub, 'mapping', {}) if kind in (1, 2) else getattr(sub, 'alternates', {}) if kind == 3 else {}
                    for source, targets in mapping.items():
                        if source not in stems:
                            continue
                        if isinstance(targets, str):
                            targets = [targets]
                        for target in targets:
                            if target in stems:
                                continue
                            stem = stems[source]
                            if tag in ('smcp', 'c2sc'):
                                stem = stem_at_baseline(font, 'H.sc')
                            elif tag in ('pcap', 'c2pc'):
                                stem = stem_at_baseline(font, 'H.pc')
                            elif tag in SMALL_TEXT_FEATURES:
                                old, new = font['glyf'][source], font['glyf'][target]
                                old.recalcBounds(font['glyf']); new.recalcBounds(font['glyf'])
                                if old.yMax <= old.yMin or new.yMax <= new.yMin:
                                    raise ValueError(f'Cannot measure text-form scale: {source} -> {target}')
                                stem *= (new.yMax - new.yMin) / (old.yMax - old.yMin)
                            stems[target] = stem
                            progress = True
    return {name: stem for name, stem in stems.items() if name not in seeds}


def latin_ligatures(font):
    """Collect the existing standard ligature outputs for the Latin trial."""
    table = font['GSUB'].table
    indices = {i for record in table.FeatureList.FeatureRecord if record.FeatureTag in ('liga', 'dlig', 'locl', 'ss16')
               for i in record.Feature.LookupListIndex}
    letters = {name for cp, name in font.getBestCmap().items()
               if 'LATIN' in unicodedata.name(chr(cp), '')}
    outputs = set()
    for index in nested_lookup_indices(table, indices):
        lookup = table.LookupList.Lookup[index]
        for subtable in lookup.SubTable:
            kind = lookup.LookupType
            if kind == 7:
                kind, subtable = subtable.ExtensionLookupType, subtable.ExtSubTable
            if kind == 4:
                outputs.update(lig.LigGlyph for first, items in subtable.ligatures.items()
                               if first in letters for lig in items
                               if all(component in letters for component in lig.Component))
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


def adjust_ligature_anchors(control, trial, changed):
    """Fit mark-to-ligature anchor x positions to final Latin advances."""
    count = 0
    for lookup in trial['GPOS'].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            kind = lookup.LookupType
            if kind == 9:
                kind, sub = sub.ExtensionLookupType, sub.ExtSubTable
            if kind != 5:
                continue
            for name, attachment in zip(sub.LigatureCoverage.glyphs, sub.LigatureArray.LigatureAttach):
                if name not in changed:
                    continue
                before, after = control['hmtx'][name][0], trial['hmtx'][name][0]
                if before <= 0:
                    raise ValueError(f'Cannot fit ligature mark anchors: {name}')
                for component in attachment.ComponentRecord:
                    for i, anchor in enumerate(component.LigatureAnchor):
                        if anchor is not None:
                            anchor = copy.deepcopy(anchor)
                            anchor.XCoordinate = round(anchor.XCoordinate * after / before)
                            component.LigatureAnchor[i] = anchor
                count += 1
    return count


def adjust_carets(control, trial, changed):
    """Retain existing proportional caret positions inside changed ligatures."""
    from fontTools.ttLib.tables import otTables
    carets = trial['GDEF'].table.LigCaretList
    if carets is None:
        return 0
    count = 0
    for glyph_index, (name, record) in enumerate(zip(carets.Coverage.glyphs, carets.LigGlyph)):
        if name not in changed:
            continue
        record = copy.deepcopy(record)
        carets.LigGlyph[glyph_index] = record
        before, after = control['hmtx'][name][0], trial['hmtx'][name][0]
        if before <= 0 or after <= len(record.CaretValue):
            raise ValueError(f'Cannot fit ligature carets: {name}')
        previous = 0
        for index, value in enumerate(record.CaretValue):
            if value.Format == 2:
                coordinates, _, _ = control['glyf'][name].getCoordinates(control['glyf'])
                original = coordinates[value.CaretValuePoint][0]
                value = otTables.CaretValue()
                value.Format = 1
                record.CaretValue[index] = value
            elif value.Format in (1, 3):
                original = value.Coordinate
            else:
                raise ValueError(f'Unsupported caret format: {name} {value.Format}')
            value.Coordinate = round(original * after / before)
            if not previous < value.Coordinate < after:
                raise ValueError(f'Invalid final caret order or bounds: {name}')
            previous = value.Coordinate
        count += 1
    return count


def adjust_math(trial, changed, scale, corrections):
    """Update existing Latin MATH records without extending their coverage."""
    if 'MATH' not in trial:
        return
    info = trial['MATH'].table.MathGlyphInfo
    italic = bool(trial['post'].italicAngle)
    records = info.MathItalicsCorrectionInfo
    if records:
        for name, value in zip(records.Coverage.glyphs, records.ItalicsCorrection):
            if name in changed:
                glyph = trial['glyf'][name]
                glyph.recalcBounds(trial['glyf'])
                overhang = glyph.xMax - trial['hmtx'][name][0]
                value.Value = max(16, round(overhang + 34)) if italic else max(0, round(overhang + (12 if overhang > 0 else 0)))
    records = info.MathTopAccentAttachment
    if records:
        for name, value in zip(records.TopAccentCoverage.glyphs, records.TopAccentAttachment):
            if name in changed:
                value.Value = round(value.Value * scale + corrections[name] / 2)
    records = info.MathKernInfo
    if records:
        for name, record in zip(records.MathKernCoverage.glyphs, records.MathKernInfoRecords):
            if name in changed:
                for side in ('TopRightMathKern', 'TopLeftMathKern', 'BottomRightMathKern', 'BottomLeftMathKern'):
                    kern = getattr(record, side)
                    if kern:
                        for value in kern.KernValue:
                            value.Value = round(value.Value * scale)


def build_trial(control, scale, stems):
    trial = copy.deepcopy(control)
    cmap = trial.getBestCmap()
    report = {'scale': scale, 'vertical_stretch': max(1, Y_STRETCH * (1 - scale) / 0.15),
              'stems': stems, 'glyphs': []}
    seen = set()
    corrections = {}
    inputs = [(char, cmap.get(ord(char)), stems['capital'] if char.isupper() else stems['figure'] if char in FIGURES else stems['lowercase'])
              for char in LETTERS + FIGURES + PUNCTUATION]
    for cp, name in sorted(cmap.items()):
        char = chr(cp)
        if ('LATIN' in unicodedata.name(char, '')
                and len(unicodedata.normalize('NFD', char)) == 1
                and not unicodedata.decomposition(char).startswith(('<sub>', '<super>'))):
            inputs.append((char, name, stems['capital'] if char.isupper() else stems['lowercase']))
    # Generated Latin capitals and their figure/punctuation companions.
    latin_names = {name for cp, name in cmap.items()
                   if 'LATIN' in unicodedata.name(chr(cp), '')}
    latin_names.update(cmap[ord(ch)] for ch in FIGURES + PUNCTUATION if ord(ch) in cmap)
    for suffix in ('.sc', '.pc'):
        reference = 'H' + suffix
        if reference not in control['glyf']:
            continue
        generated_stem = stem_at_baseline(control, reference)
        for base in sorted(latin_names):
            name = base + suffix
            if name in control['glyf'] and (not control['glyf'][name].isComposite()
                    or name in ('Ldot.sc', 'germandbls.sc', 'napostrophe.sc')):
                inputs.append((name, name, generated_stem))
    feature_seeds = {name: stem for _, name, stem in inputs if name is not None}
    for cp, name in cmap.items():
        if ('LATIN' in unicodedata.name(chr(cp), '')
                and not unicodedata.decomposition(chr(cp)).startswith(('<sub>', '<super>'))):
            feature_seeds.setdefault(name, stems['capital'] if chr(cp).isupper() else stems['lowercase'])
    feature_stems = text_feature_stems(control, feature_seeds)
    for name, stem in sorted(feature_stems.items()):
        if not control['glyf'][name].isComposite():
            inputs.append((name, name, stem))
    ligatures = set(latin_ligatures(control))
    inputs += [(name, name, stems['lowercase']) for name in sorted(ligatures)]
    for char, name, stem in inputs:
        if name is None:
            raise ValueError(f'Missing trial input U+{ord(char):04X}')
        if name in seen:
            continue
        seen.add(name)
        p = path_of(control, name)
        separated = condensed_flat_accent(control, name, scale, stem)
        q, correction = separated if separated is not None else condensed_path(p, stem, scale)
        compensation = 1.0
        if len(list(q.contours)) != len(list(p.contours)):
            compensation = 0.0
        construction = 'outline expansion'
        if name in ('period', 'colon', 'ellipsis'):
            glyph, correction = fit_dot_spacing(control, name, scale, stem)
            compensation = 1.0
            construction = 'dot spacing with unchanged outlines'
        elif compensation < 1:
            glyph, correction = fit_baseline_stems(control, name, scale, stem)
            compensation = 1.0
            construction = 'baseline stem fitting'
        else:
            pen = TTGlyphPen(None)
            q.draw(Cu2QuPen(pen, 1.0, reverse_direction=True))
            glyph = pen.glyph(dropImpliedOnCurves=True)
        trial['glyf'][name] = glyph
        glyph.recalcBounds(trial['glyf'])
        original = control['glyf'][name]
        # Earlier build stages may reshape component glyphs without refreshing parents.
        original.recalcBounds(control['glyf'])
        if glyph.numberOfContours != len(list(p.contours)):
            raise ValueError(f'{scale} {name}: expansion changed contour count')
        if (glyph.yMin, glyph.yMax) != (original.yMin, original.yMax):
            drift = max(abs(glyph.yMin - original.yMin), abs(glyph.yMax - original.yMax))
            height = glyph.yMax - glyph.yMin
            if drift > 1:
                glyph, correction = fit_baseline_stems(control, name, scale, stem)
                trial['glyf'][name] = glyph
                glyph.recalcBounds(trial['glyf'])
                construction = 'baseline stem fitting'
                compensation = 1.0
                height = glyph.yMax - glyph.yMin
                if (glyph.yMin, glyph.yMax) != (original.yMin, original.yMax):
                    raise ValueError(f'{scale} {name}: stem fitting changed vertical bounds')
            if height <= 0:
                raise ValueError(f'{scale} {name}: cannot fit zero-height outline')
            bottom = glyph.yMin
            ratio = (original.yMax - original.yMin) / height
            for i, (x, y) in enumerate(glyph.coordinates):
                glyph.coordinates[i] = (x, round(original.yMin + (y - bottom) * ratio))
            glyph.recalcBounds(trial['glyf'])
            construction += ' with bounded height fitting'
            if (glyph.yMin, glyph.yMax) != (original.yMin, original.yMax):
                raise ValueError(f'{scale} {name}: height fitting changed integer vertical bounds')
        advance = round(control['hmtx'][name][0] * scale + correction)
        trial['hmtx'][name] = (advance, glyph.xMin)
        corrections[name] = correction
        report['glyphs'].append({'character': char, 'glyph': name,
                                'advance_before': control['hmtx'][name][0],
                                'advance_after': advance,
                                'stem_compensation': compensation,
                                'construction': construction,
                                'vertical_stretch_used': 1 if construction == 'baseline stem fitting' else max(1, Y_STRETCH * (1 - scale) / 0.15, correction / 0.8)})
    adjusted = set(seen)
    report['accented_composites'] = place_latin_accents(control, trial, adjusted, scale, stems['lowercase'], corrections, feature_stems)
    missing_features = set(feature_stems) - adjusted
    if missing_features:
        raise ValueError(f'Unadjusted text feature forms: {sorted(missing_features)}')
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
    report['mark_ligatures'] = adjust_ligature_anchors(control, trial, adjusted)
    report['caret_ligatures'] = adjust_carets(control, trial, adjusted)
    adjust_math(trial, adjusted, scale, corrections)
    trial['OS/2'].usWidthClass = 5 if scale >= 0.95 else 4 if scale >= 0.875 else 3
    code = round(scale * 1000)
    return trial, report



def apply(font, scale):
    if not 0.85 <= scale <= 1:
        raise ValueError('LATIN_WIDTH must be between 0.85 and 1')
    if scale == 1:
        return None
    cmap = font.getBestCmap()
    zero = sorted((c.bounds for c in path_of(font, cmap[ord('0')]).contours), key=lambda b: b[0])
    stems = {'capital': stem_at_baseline(font, cmap[ord('H')]),
             'lowercase': stem_at_baseline(font, cmap[ord('l')]),
             'figure': zero[1][0] - zero[0][0]}
    result, report = build_trial(font, scale, stems)
    for tag in ('glyf', 'hmtx', 'GPOS', 'GDEF', 'OS/2', 'MATH'):
        if tag in result:
            font[tag] = result[tag]
    font.setGlyphOrder(result.getGlyphOrder())
    classify_copies(font, strict=False)
    return report


def classify_copies(font, strict=True):
    classes = font['GDEF'].table.GlyphClassDef.classDefs
    for name in font.getGlyphOrder():
        if name.endswith('.widthcontrol'):
            original = name.removesuffix('.widthcontrol')
            if original not in classes:
                if strict:
                    raise ValueError(f'Copied glyph has no source GDEF class: {original}')
                continue
            classes[name] = classes[original]

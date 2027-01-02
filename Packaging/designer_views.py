"""Static Designer save checks for one-channel desktop examples.

compare(before, after) accepts two in-memory mappings of exact file basenames
to bytes. Missing required documents or malformed structure raise ValueError.
The main counts describe the input. Keys ending in After describe the save.
nodes excludes the root. xyChanged and zChanged count distinct original paths
changed in either the model or the parameter file. New generated children
and pre-existing unresolved names are counted separately from removals.
tabs, graphs and series refer to Qt. legacyRows counts numbered UWatchFrame
records, not implicitly converted tabs. bindingChanges includes either axis,
channel, cell and slice. Graph axes, appearance, controller preferences and
settings.qt changes are reported separately. details contains only observed
exceptions, with counts retained for ordinary upgrades, additions and settings.
No GUI, model execution, property resolution or graph equivalence is inferred.
Use project_graph separately to check links, classes and property values.
"""
from __future__ import annotations

from collections import Counter
import math
import re
from xml.etree import ElementTree as ET

from layout import require
from project_graph import xml

MAIN = 'UGEngineControllWidget'
WATCH = MAIN + '.UWatch'
OLD = MAIN + '.UDrawEngineWidget'
NEW = MAIN + '.UModernDiagramContainerWidget'


def _one(parent, tag):
    found = parent.findall(tag)
    require(len(found) == 1, 'Expected one ' + tag)
    return found[0]


def _float(value):
    n = float(value.replace(',', '.'))
    require(math.isfinite(n), 'Nonfinite setting')
    return n


def _model(doc, tag):
    require(doc.tag == tag and len(doc) == 1, 'Expected ' + tag)
    result = {}

    def add(node, prefix):
        path = prefix + node.tag
        require(path not in result and node.get('Class'), 'Duplicate or untyped node ' + path)
        fields = node.findall('Parameters/Coord')
        pos = None
        if fields:
            pos = tuple(_float(t) for t in (fields[0].text or '').split())
            require(len(fields) == 1 and len(pos) == 3 and fields[0].get('Size', '3') == '3',
                    'Invalid Coord at ' + path)
        result[path] = (node.get('Class'), pos)
        for child in node.findall('Components/*'):
            add(child, path + '.')
    add(doc[0], '')
    require(len(result) == sum('Class' in n.attrib for n in doc.iter()), 'Misplaced node')
    return result


def _read(files):
    require(all(isinstance(n, str) and n not in ('', '.', '..') and not re.search(r'[\\/:]', n)
                and isinstance(b, bytes) for n, b in files.items()), 'Expected basenames and bytes')
    names = [name for name in files if name.lower() == 'project.ini']
    require(len(names) == 1, 'Expected one project.ini')
    ini = xml(files[names[0]])
    require(ini.tag == 'Project' and ini.findtext('MultiGeneral/NumEngines', '1') == '1',
            'Expected one channel')
    general = _one(ini, 'General')
    version = ini.get('Version', '1.0')
    require(version in ('1.0', '2.0', '2.1'), 'Unknown INI version')
    channel = general
    if ini.find('Channels') is not None:
        channels = _one(ini, 'Channels')
        require(len(channels) == 1, 'Unexpected channel count')
        channel = _one(channels, 'ch00')

    def referenced(element, key):
        name = _one(element, key).text or ''
        require(re.fullmatch(r'[A-Za-z0-9_-]+\.xml', name) and name in files, 'Missing ' + key)
        return xml(files[name])

    ui = referenced(general, 'InterfaceFileName')
    require(ui.tag == 'Interfaces', 'Invalid InterfaceFileName root')
    models = [_model(referenced(channel, name), tag)
              for name, tag in [('ModelFileName', 'Save'), ('ParametersFileName', 'SaveProperties')]]
    return version, general, ui, models


def _indexed(parent, count, prefix, first=0):
    size = int(_one(parent, count).text or '-1')
    require(0 <= size <= len(parent), 'Invalid ' + count)
    items = {e.tag: e for e in parent if re.fullmatch(prefix + r'\d+', e.tag)}
    require(len(items) == size == sum(e.tag in items for e in parent), 'Inconsistent ' + count)
    names = [prefix + str(i + first) for i in range(size)]
    require(set(names) == items.keys(), 'Invalid numbering for ' + count)
    return [items[name] for name in names]


def _role(series, axis):
    # PlotDocument::loadPlotDocument uses explicit roles in preference to
    # backward-compatible SerieNameComponent/Property and SerieJx/Jy.
    key = 'Serie' + axis
    kind = int(series.findtext(key+'Kind', '0' if axis == 'X' else '1'))
    if kind == 0:
        return (0,)
    require(kind == 1, 'Unknown role kind')
    old = axis == 'Y' and series.find('SerieYKind') is None
    name = 'SerieName' if old else key
    addr = 'Serie' if old else key
    return (kind, series.findtext(name+'Component', ''), series.findtext(name+'Property', ''),
            int(series.findtext(addr+'Jx', '-1')), int(series.findtext(addr+'Jy', '-1')),
            int(series.findtext(key+'Slice', '0')))


def _settings(node, text='', numbers=''):
    return {**{k: node.findtext(k, '') for k in text.split()},
            **{k: _float(node.findtext(k)) for k in numbers.split() if node.find(k) is not None}}


def _plots(ui):
    tabs, panels, series, visual, limits = {}, {}, {}, {}, {}
    if ui.find(WATCH) is None:
        require(not any(e.tag.startswith(WATCH+'.') for e in ui), 'Orphan watch tab')
        return tabs, panels, series, visual, limits
    w = _one(ui, WATCH)
    names = _one(w, 'Tabs')
    require(len(names) == int(_one(w, 'TabCount').text or '-1'), 'Wrong TabCount')
    by_tag = Counter(e.tag for e in ui if e.tag.startswith(WATCH+'.'))
    for i in range(1, len(names)+1):
        name = _one(names, 'name_'+str(i)).text
        require(name and name not in tabs and by_tag[WATCH+'.'+name] == 1, 'Missing or duplicate tab')
        t = next(v for v in ui if v.tag == WATCH+'.'+name)
        grid = tuple(int(_one(t, n).text or '0') for n in ('GridRowCount', 'GridColCount'))
        tabs[name] = grid
        gs = _indexed(t, 'GraphCount', 'graph_')
        require(min(grid) > 0 and len(gs) == grid[0]*grid[1], 'Wrong graph grid')
        for index, g in enumerate(gs):
            slot = (name, index)
            panels[slot] = g.findtext('VizKind', 'TimeSeries')
            limits[slot] = _settings(g, numbers='AxisXmin AxisXmax AxisXrange AxisYmin AxisYmax')
            visual[slot] = _settings(g, 'ChartTitle AxisXName AxisYName')
            for key, default in [('FixedXRange',0), ('FixedYRange',0), ('TitleVisible',1),
                                 ('PanelVisible',1), ('LegendVisible',1), ('TrackLatest',1)]:
                visual[slot][key] = int(g.findtext(key, str(default)))
            for n, s in enumerate(_indexed(g, 'SeriesCount', 'serie_')):
                address = (*slot, n)
                channel = -1 if s.findtext('SerieFollowActive') == '1' else int(s.findtext('SerieChannel', '0'))
                series[address] = (channel, _role(s, 'X'), _role(s, 'Y'))
                visual[address] = _settings(s, 'SerieName', 'SerieWidth SerieLineType SerieColor SerieYShift')
                visual[address]['SerieEnabled'] = int(s.findtext('SerieEnabled', '1'))
    require(len(by_tag) == len(tabs), 'Unlisted watch tab')
    return tabs, panels, series, visual, limits


def _legacy(ui):
    """Preserve old forms even when no numbered series are present."""
    if ui.find('UWatchForm') is None:
        return None, 0, 0
    w = _one(ui, 'UWatchForm')
    def signature(e):
        return e.tag, sorted(e.attrib.items()), (e.text or '').strip(), [signature(c) for c in e]
    rows = sum(bool(re.fullmatch(r'ch\d+', c.tag)) for f in w if f.tag.startswith('UWatchFrame_') for c in f)
    return signature(w), int(w.findtext('PageCount','0')), rows


def _controllers(ui):
    keys = [MAIN, WATCH, OLD, NEW]
    for name in keys:
        require(len(ui.findall(name)) <= 1, 'Duplicate controller ' + name)
    return {'main': ui.find(MAIN), 'watch': ui.find(WATCH),
            'diagram': ui.find(NEW) if ui.find(NEW) is not None else ui.find(OLD)}


def _compare(before, after):
    v0, i0, u0, m0 = _read(before)
    v1, i1, u1, m1 = _read(after)
    result = dict(version=v0, versionAfter=v1, interfaceChanged=before[i0.findtext('InterfaceFileName')]
                  != after[i1.findtext('InterfaceFileName')])
    details = {}

    def record(label, changes):
        result[label] = len(changes)
        if changes:
            details[label] = changes[:8]

    # Count a path once even when both model documents contain the same change.
    a, b = m0[0], m1[0]
    upper = lambda path: path.count('.') == 1
    result.update(nodes=len(a)-1, nodesAfter=len(b)-1, upper=sum(map(upper,a)), upperAfter=sum(map(upper,b)),
                  added=len(b.keys()-a.keys()), addedUpper=sum(map(upper,b.keys()-a.keys())))
    record('removed', sorted(a.keys()-b.keys()))
    record('classChanged', sorted(k for k in a.keys() & b.keys() if a[k][0] != b[k][0]))
    for suffix, pair in [('',m0), ('After',m1)]:
        model, params = pair
        record('documentMismatch'+suffix,
               sorted(k for k in model.keys() | params.keys() if model.get(k) != params.get(k)))
        record('missingCoord'+suffix, sorted(k for k in model if model[k][1] is None))
    for label, region in [('xyChanged',slice(0,2)), ('zChanged',slice(2,3))]:
        changes = {}
        for file, x, y in zip(('model','parameters'),m0,m1):
            for k in sorted(x.keys() & y.keys()):
                origin, saved = x[k][1], y[k][1]
                if origin and saved and origin[region] != saved[region]:
                    changes.setdefault(k, dict(path=k, file=file, before=origin, after=saved))
        record(label, list(changes.values()))
        result[label+'Upper'] = sum(map(upper, changes))

    c0, c1 = _controllers(u0), _controllers(u1)
    record('controllersLost', [k for k in c0 if c0[k] is not None and c1[k] is None])
    result['controllersAdded'] = sum(c0[k] is None and c1[k] is not None for k in c0)
    result['diagramUpgrade'] = u0.find(OLD) is not None and u1.find(NEW) is not None
    result['visibilityChanges'] = sum(c0[k].findtext('FormPosition/Visible') !=
                                      c1[k].findtext('FormPosition/Visible') for k in c0
                                      if c0[k] is not None and c1[k] is not None)
    # Whole-window coordinates move to user preferences. They are not node positions.
    for suffix, ui in [('',u0), ('After',u1)]:
        result['windowRects'+suffix] = sum(e.find('Width') is not None for e in ui.iter('FormPosition'))
    result.update(settingsAdded='settings.qt' not in before and 'settings.qt' in after,
                  settingsRemoved='settings.qt' in before and 'settings.qt' not in after,
                  settingsChanged='settings.qt' in before and 'settings.qt' in after
                  and before['settings.qt'] != after['settings.qt'],
                  descriptionChanged=i0.findtext('ProjectDescriptionFileName') != i1.findtext('ProjectDescriptionFileName'))
    record('generalChanges', [k for k in ('ProjectMode','ProjectAutoSaveFlag','ProjectAutoSaveStateFlag',
                                           'ProjectAutoSaveModelTimeInterval','MTUpdateInterfaceInterval','GuiUpdateMode')
                              if i0.findtext(k,'30' if k=='MTUpdateInterfaceInterval' else '0') !=
                              i1.findtext(k,'30' if k=='MTUpdateInterfaceInterval' else '0')])

    legacy0, pages0, rows0 = _legacy(u0)
    legacy1, pages1, rows1 = _legacy(u1)
    result.update(legacy=legacy0 is not None, legacyAfter=legacy1 is not None, legacyPages=pages0,
                  legacyPagesAfter=pages1, legacyRows=rows0, legacyRowsAfter=rows1,
                  legacyChanged=legacy0 != legacy1, legacyLost=legacy0 is not None and legacy1 is None)

    t0, g0, s0, style0, limits0 = _plots(u0)
    t1, g1, s1, style1, limits1 = _plots(u1)
    for label, x, y in [('tabs',t0,t1), ('graphs',g0,g1), ('series',s0,s1)]:
        result[label] = len(x)
        result[label+'After'] = len(y)
        record(label+'Removed', sorted(x.keys()-y.keys()))
        result[label+'Added'] = len(y.keys()-x.keys())
    result['tabOrderChanged'] = list(t0) != list(t1)
    record('gridChanges', sorted(k for k in t0.keys() & t1.keys() if t0[k] != t1[k]))
    record('graphChanges', sorted(k for k in g0.keys() & g1.keys() if g0[k] != g1[k]))
    record('bindingChanges', [dict(slot=k, before=s0[k], after=s1[k])
                              for k in sorted(s0.keys() & s1.keys()) if s0[k] != s1[k]])
    record('styleChanges', [dict(slot=k, fields=sorted(f for f in style0[k].keys() | style1[k].keys()
                                                       if style0[k].get(f) != style1[k].get(f)))
                            for k in sorted(style0.keys() & style1.keys()) if style0[k] != style1[k]])
    result['axisChanges'] = sum(limits0[k] != limits1[k] for k in limits0.keys() & limits1.keys())
    for axis in ('AxisXmin','AxisXmax','AxisXrange','AxisYmin','AxisYmax'):
        result[axis+'Changes'] = sum(limits0[k].get(axis) != limits1[k].get(axis)
                                    for k in limits0.keys() & limits1.keys())
    for suffix, model, series in [('',a,s0), ('After',b,s1)]:
        names = {path.partition('.')[2] for path in model}
        result['unmatched'+suffix] = sum(any(role[0] and role[1] not in names for role in binding[1:])
                                          for binding in series.values())
    if details:
        result['details'] = details
    return result


def compare(before, after) -> dict:
    """Compare two project snapshots without reading external files."""
    try:
        return _compare(before, after)
    except (ET.ParseError, TypeError) as exc:
        raise ValueError('Malformed project data') from exc

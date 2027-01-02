"""Resolve stable command names in the Qt source inventory for context help tests."""
from collections import defaultdict
from pathlib import PurePosixPath
import re

import gui_commands as g
from inventory import require

CHANNEL = "Rdk/GUI/Qt/UCalculationChannelsWidget"


def scrub(text):
    return [m for m in g.LEX.finditer(text) if not m[0].startswith(('//','/*'))]


class Unit:
    """Parse Qt connections and top-level method targets, keeping offsets for a reviewer."""
    def __init__(self, path, text):
        self.path, self.text = path, text
        self.matches = scrub(text)
        self.tokens = [m[0] for m in self.matches]
        self.offset = {m.start(): i for i, m in enumerate(self.matches)}
        self.links, self.methods = defaultdict(list), {}
        self.calls = []
        t = self.tokens
        braces = []
        ends = {}
        for i, name in enumerate(t):
            if name == '{':
                braces.append(i)
            elif name == '}' and braces:
                ends[braces.pop()] = i
        for i, name in enumerate(t[:-1]):
            if t[i+1] != '(':
                continue
            if name in ('connect', 'setMenu', 'setProperty', 'setObjectName', 'add', 'button',
                        'UContextHelp', 'addButton', 'setShortcut', 'addAction'):
                args, _ = g.arguments(t, i+1)
                self.calls.append((name, args, i))
                if name == 'connect' and len(args) >= 3 and re.search(
                        r'(?:clicked|activated|triggered|toggled|accepted|rejected|textEdited)\b', args[1]):
                    self.links[args[0]].append((i, args))
            if i>=2 and t[i-1]=='::' and re.fullmatch(r'\w+', name):
                _, j = g.arguments(t, i+1)
                if j+1 in ends:
                    self.methods[t[i-2]+'::'+name] = (i, ''.join(t[j+1:ends[j+1]+1]))

    def line(self, i):
        return self.text.count('\n', 0, self.matches[i].start())+1

    def site(self, row):
        start = self.offset[sum(len(s) for s in self.text.splitlines(True)[:row['line']-1]) + row['column']-1]
        api = start + int(self.tokens[start] == 'new')
        if self.tokens[api+1] != '(':
            return start, []
        return start, g.arguments(self.tokens, api+1)[0]


def identity(row, unit):
    """Keep actual objectName apart from the internal key of an unnamed call site."""
    stem=PurePosixPath(row['source']).stem
    symbol=row.get('variable')
    name=row['name']
    if row['source']==CHANNEL+'.ui':
        name=next((g.caption(args[0]) for call,args,i in unit.calls
                   if call=='setObjectName' and unit.tokens[i-2]==name),name)
    if name:
        return name, name
    if row['kind']=='shortcut':
        return stem+'::key/'+row['shortcut'], None
    if symbol and symbol!='action':
        return stem+'::'+symbol, None
    _,args=unit.site(row)
    # Equal variable names (recent/configurable menus) need distinct stable selectors.
    title=row['label']
    if not title:
        title={'ScenarioLauncher': 'switch-*' if row['api']=='addAction' else 'startup-mode',
               'NeuronLabDiagram':'link-target', 'NeuronLabWorkspace':'export-format',
               'Series':'open-point', 'TrainingPlot':'select-point', 'UiDensity':'density-mode',
               'PatternDatasetWidget':'assign' if 'roles()' in args[0] else 'move',
               'StructuralTrainingMainWindow':'wizard*' if args[0]=='exp' else 'new*',
               'UGEngineControlWidget':{('descriptor.title',):'custom-widget',
                                         ('displayName',):'recent-project'}.get(tuple(args))}.get(stem)
        require(title,'missing identifier for a dynamic site in '+stem)
    return stem+'::'+row['api']+'/'+title, None

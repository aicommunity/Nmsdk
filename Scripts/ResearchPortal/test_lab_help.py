"""Cross-check laboratory controls against native and portable help destinations."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import unittest

import gui_commands as g
import help_commands as cc
from inventory import check_content, json_object, require
from guide_bundle import Body, ROOT


LAB = Path("Libraries/Nmsdk-PulseLib/GUI/Qt/NeuronLab")
PAGE = "neuron-lab.html"


def chapters(root, lang):
    file = Path("Bin/Help")/lang/PAGE
    series_hash = {"ru": "a5ae68e51a65f4d1f75951cd78b1d0257949b04eeff1c07132284d2aa293f985",
                   "en": "06aef2a24894e85476ed39d95a98caa48435064bd3682bd9ffe2fb95c438c168"}
    body = (root/file).read_text(encoding="utf-8-sig")
    check_content(body)
    example = body[body.index('<h2><a name="series">'):].split("</body>", 1)[0].split("\n<h2>", 1)[0].strip()
    require(sha256(example.encode()).hexdigest() == series_hash[lang] and body.count("PGenerator.Delay") == 1,
            lang+" #series example changed")
    page = Body(PAGE, body)
    anchors = [e["anchor"] for e in page.page.entries[1:]]
    require(len(set(anchors)) == len(anchors) and all(anchors), lang+" missing or duplicate anchor")
    require(("designer", "save") in page.links and ("designer", None) in page.links, lang+" missing Designer links")
    for target, name in page.links:
        target_file = file.with_name(target+".html")
        text = body if target == "neuron-lab" else (root/target_file).read_text(encoding="utf-8-sig")
        require(not name or f'name="{name}"' in text, lang+" broken link "+str((target, name)))
    return anchors


def bindings(path, text, topics, allowed):
    """Match the constructor, immediate assignment or helper body, including unnamed actions."""
    unit = cc.Unit(path, text)
    tokens = unit.tokens
    flat = "".join(tokens)
    groups = {}
    for address, names in re.findall(r'UContextHelp::assign\("([^"]+)",\{([^}]+)\}\);', flat):
        for name in names.split(","):
            require(name not in groups, "duplicate group member "+name)
            groups[name] = address
    locations = []
    for row in g.cpp_entries(path, text, Counter()):
        key, _ = cc.identity(row, unit)
        require(key in topics, "unknown command "+key)
        address = topics[key]
        prop = f'->setProperty("helpTopic","{address}");'
        n, _ = unit.site(row)
        _, end = g.arguments(tokens, n+1+int(tokens[n]=="new"))
        suffix = "".join(tokens[end+1:end+26])
        name = row.get("variable")
        if name:
            obj = {"recentButton":"c.recentButton", "pinRef":"cmp.pinRef"}.get(name, name)
            ok = suffix.startswith(";"+obj+prop) or groups.get(obj)==address
        elif tokens[n]=="shortcut":
            ok = "autoa=newQShortcut(key,this);a->setContext(Qt::WidgetWithChildrenShortcut);a"+prop in flat
        elif tokens[n-4:n]==["modelAction","(","menu","."]:
            ok = suffix.startswith(");") and "automodelAction=[editable](QAction*item){item"+prop+"item->setEnabled(editable);};" in flat
        else:
            ok = suffix.startswith(prop)
        require(ok, f'{path}:{row["line"]} {key} must point to {address}')
        locations.append(key)
    extra = {
        "NeuronLabDiagram": {"canvas":"diagram", "find":"diagram", "linkMenu->menuAction()":"structure",
                             "sub->menuAction()":"structure"},
        "Series": {"menu":"points", "l->parentWidget()":"series-plan"},
        "NeuronLabWorkspace": {"d.":"channel", "plot":"signals", "cmp.other":"compare", "cmp.input":"until",
                               "lesson->parentWidget()":"article", "results->parentWidget()":"compare"},
        "NeuronLabMainWindow": {"panel.":"exit", "workspace":"catalog"},
        "Editors": {"ed.linkRow":"structure", "l->parentWidget()":"model"},
    }
    for obj, anchor in (extra.get(Path(path).stem, {}) if path.endswith('.cpp') else {}).items():
        address = PAGE+"#"+anchor
        prop = ("" if obj.endswith(".") else "->")+f'setProperty("helpTopic","{address}");'
        require(obj+prop in flat or groups.get(obj)==address, "missing focus topic "+obj)
    require(all(x in allowed for x in re.findall(r'"(neuron-lab\.html#[^"]+)"', flat)), "unknown C++ topic")
    return locations



class LabHelpTopics(unittest.TestCase):
    def setUp(self):
        manifest = ROOT/"Tests/Integration/GUI/LabHelpTopics.json"
        self.topics = json.loads(manifest.read_bytes(), object_pairs_hook=json_object)
        anchors = chapters(ROOT, "ru")
        self.assertEqual(len(anchors), 24)
        self.assertEqual(anchors, chapters(ROOT, "en"))
        self.allowed = {PAGE+"#"+x for x in anchors}
        self.assertLessEqual(set(self.topics.values()), self.allowed)

    def test_controls(self):
        self.assertEqual(len(self.topics), 92)
        self.assertEqual(self.topics["neuronLabCopy"], PAGE+"#designer")
        found = []
        # Scan the entire native editor tree so a new source file cannot evade the inventory.
        for file in sorted((ROOT/LAB).rglob("*")):
            if file.suffix not in {".cpp", ".h", ".ui"}:
                continue
            path = file.relative_to(ROOT).as_posix()
            text = file.read_text(encoding="utf-8-sig")
            if file.suffix == ".ui":
                self.assertFalse(list(g.form_entries(path, text)), path)
            else:
                found.extend(bindings(path, text, self.topics, self.allowed))
        self.assertCountEqual(found, self.topics.keys())

    def test_unrelated_but_valid_destinations(self):
        count = 0
        for file in sorted((ROOT/LAB).glob("*.cpp")):
            path = file.relative_to(ROOT).as_posix()
            text = file.read_text(encoding="utf-8-sig")
            for key in ("stimulus", "layout", "designer", "lanes", "points", "run", "structure", "diagram"):
                old = PAGE+"#"+key
                if old in text:
                    with self.subTest(path=path, key=key), self.assertRaises(ValueError):
                        bindings(path, text.replace(old, PAGE+"#mode"), self.topics, self.allowed)
                    count += 1
        self.assertGreaterEqual(count, 9)

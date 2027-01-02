"""Audit native training actions and compare their topics with the existing UI inventory."""
from collections import Counter
import json
from pathlib import Path
import re
import runpy
import unittest

import gui_commands as g
import help_commands as cc
from inventory import check_content, json_object, require
from guide_bundle import Body, ROOT


TRAIN = Path("Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining")
PAGES = ("training", "training-controls", "training-data", "training-history", "training-plots", "training-results")


def bindings(path, text, topics):
    """Check all sites, including helper-created actions and per-spike menus."""
    unit = cc.Unit(path, text)
    tokens = unit.tokens
    flat = "".join(tokens)
    groups = {}
    for address, names in re.findall(r'UContextHelp::assign\("([^"]+)",\{([^}]+)\}\);', flat):
        for name in names.split(","):
            require(name not in groups, "duplicate group member "+name)
            groups[name] = address
    found = []
    for row in g.cpp_entries(path, text, Counter()):
        key, _ = cc.identity(row, unit)
        require(key in topics, "unknown command "+key)
        address = topics[key]
        prop = f'->setProperty("helpTopic","{address}");'
        n, args = unit.site(row)
        _, end = g.arguments(tokens, n+1+int(tokens[n]=="new"))
        suffix = "".join(tokens[end+1:end+26])
        name = row.get("variable")
        if row["api"]=="shortcut":
            ok = groups.get(args[0])==address and 'active->setProperty("helpTopic",b->property("helpTopic"));' in flat
        elif row["api"]=="make" and name!="tile":
            rule = re.search(r'if\((id=="quickIris"[^;]*?)\)btn'+re.escape(prop), flat)
            ok = rule and f'id=="{key}"' in rule[1]
        elif key in ("PatternDatasetWidget::action/move", "PatternDatasetWidget::action/assign"):
            ok = "".join(tokens[n-4:n])=="rowActions.append(" and "for(auto*item:rowActions)item"+prop in flat
        elif name in ("actCopy", "actDup", "actMean", "actJitter", "actDel"):
            ok = bool(re.search(r'rowActions(?:\{[^}]*\b|\.append\()'+name+r'\b',flat)) and "for(auto*item:rowActions)item"+prop in flat
        elif key=="TrainingPlot::addAction/select-point":
            ok = suffix.startswith(';action'+prop+'action->setData(index);')
        elif name:
            ok = groups.get(name)==address or name+prop in flat
        else:
            ok = suffix.startswith(prop)
        require(ok, f'{path}:{row["line"]} {key} must point to {address}')
        found.append(key)
    if path.endswith("StructuralTrainingMainWindow.cpp"):
        require('view->menuAction()->setProperty("helpTopic","training-controls.html#navigation");'
                'NMSDK::Gui::UiDensityController::instance()->addMenu(view,' in flat, "density before registration")
    return found



class TrainingHelpTopics(unittest.TestCase):
    def setUp(self):
        manifest = ROOT/"Tests/Integration/GUI/TrainingHelpTopics.json"
        self.controls = json.loads(manifest.read_bytes(), object_pairs_hook=json_object)
        self.topics = {k: v["topic"] for k, v in self.controls.items()}

    def test_existing_manual(self):
        lookup = runpy.run_path(str(ROOT/"Scripts/StructuralTraining/check_manual.py"))
        pages = lookup["verify"]("ru")
        self.assertEqual(pages, lookup["verify"]("en"))
        self.assertGreaterEqual(len(lookup["names"]), 139)
        for key, row in self.controls.items():
            page, anchor = row["topic"].split("#")
            self.assertIn(anchor, pages[page], key)
            for name in row["controls"]:
                self.assertEqual(lookup["mapping"][name].replace("#", ".html#"), row["topic"], key)
        for stem in PAGES:
            entries = []
            for lang in ("ru", "en"):
                path = ROOT/"Bin/Help"/lang/(stem+".html")
                text = path.read_text(encoding="utf-8-sig")
                check_content(text)
                entries.append([e["anchor"] for e in Body(path.name, text).page.entries])
            self.assertEqual(*entries, stem)

    def test_controls(self):
        self.assertEqual(len(self.controls), 78)
        found = []
        for file in sorted((ROOT/TRAIN).rglob("*")):
            if file.suffix not in {".cpp", ".h", ".ui"}:
                continue
            path = file.relative_to(ROOT).as_posix()
            text = file.read_text(encoding="utf-8-sig")
            if file.suffix == ".ui":
                self.assertFalse(list(g.form_entries(path, text)), path)
            else:
                found.extend(bindings(path, text, self.topics))
        self.assertCountEqual(found, self.topics.keys())

    def test_unrelated_but_valid_destinations(self):
        count = 0
        for file in sorted((ROOT/TRAIN).glob("*.cpp")):
            path = file.relative_to(ROOT).as_posix()
            text = file.read_text(encoding="utf-8-sig")
            for address in sorted({self.topics[key] for key in bindings(path, text, self.topics)}):
                changed = text.replace('"'+address+'"', '"training-controls.html#status"')
                with self.subTest(path=path, topic=address), self.assertRaises(ValueError):
                    bindings(path, changed, self.topics)
                count += 1
        self.assertGreaterEqual(count, 20)

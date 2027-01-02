"""Cross-check named and dynamically constructed Designer actions with both manuals."""
from collections import Counter
import json
import re
import unittest

import gui_commands
import help_commands
from guide_bundle import ROOT
from inventory import json_object, require

QT = ROOT/"Rdk/GUI/Qt"
OWNER = "UGEngineControlWidget"
SHELL = "UGuiShellController"
STRIP = "UEngineControlStripWidget"


def targets():
    return json.loads((ROOT/"Tests/Integration/GUI/WindowHelpTopics.json").read_bytes(),
                      object_pairs_hook=json_object)


def window_entries(path, source):
    omitted = Counter()
    rows = list(gui_commands.cpp_entries(path, source, omitted))
    require(omitted["watch_placement"] == int(path == gui_commands.WATCH_HOST),
            "Expected one placement of the Designer Watch shortcut")
    for row in rows:
        require(row.get("variable"), "Unreviewed window command at " + row["id"])
    return rows


def bindings():
    result = {}
    captions = {}
    for stem in (OWNER, SHELL):
        file = QT/(stem+".cpp")
        source = file.read_text(encoding="utf-8-sig")
        flat = "".join(m[0] for m in gui_commands.LEX.finditer(source) if not m[0].startswith(("//","/*")))
        rows = window_entries(file.relative_to(ROOT).as_posix(), source)
        assigned = {}
        for address, names in re.findall(r'UContextHelp::assign\("([^"]+)",\{([^}]+)\}\);', flat):
            for name in names.split(","):
                if name == "action" or not any(row["variable"] == name for row in rows):
                    continue
                require(name not in assigned, "Ambiguous help for "+name)
                assigned[name] = address
        for row in rows:
            variable = row["variable"]
            key = stem+"::"+variable
            if variable == "action":
                line = source.splitlines()[row["line"]-1].strip()
                item = {"QAction *action = currentMenu->addAction(descriptor.title);": "custom-widget",
                        "QAction* action = ui->menuRecentConfigs->addAction(displayName);": "recent-project"}[line]
                receiver = re.escape(line.replace(" ",""))
                topic, = re.findall(receiver+r'UContextHelp::assign\("([^"]+)",\{action\}\);', flat)
                key = stem+"::addAction/"+item
            else:
                topic = assigned[variable]
                if variable == "restoreLayout":
                    key = stem+"::addAction/Restore window layout"
                elif row["name"]:
                    key = row["name"]
            require(key not in result, "Duplicate "+key)
            result[key] = topic
            if row["label"]:
                captions[key] = row["label"]
    return result, captions


def check_map(mapping, actual):
    require(len(mapping) == 26 and actual == mapping, "Window command binding changed")
    require(Counter(address.split("#")[1] for address in mapping.values()) ==
            {"layout":9, "open":1, "theme":2, "preset":4, "hosts":10}, "Missing topic")


class WindowCommands(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.topics = targets()
        cls.actual, cls.labels = bindings()

    def test_window_targets(self):
        check_map(self.topics, self.actual)
        strip = (QT/(STRIP+".cpp")).read_text(encoding="utf-8-sig")
        self.assertIn('new UContextHelp(this,m_application,"index.html",host->property("designerHelpLanguage")', strip)
        self.assertIn('dst->menuAction()->setProperty("helpTopic",src->menuAction()->property("helpTopic"))', strip)
        self.assertIn('dst->addAction(action);', strip)

    def test_both_languages(self):
        for lang in ("ru", "en"):
            source = (ROOT/f"Bin/Help/{lang}/designer.html").read_text(encoding="utf-8-sig")
            for key,topic in self.topics.items():
                section = source.split('name="'+topic.split("#")[1]+'"')[1].split("<h2>")[0]
                if key in self.labels:
                    self.assertIn(self.labels[key],section)
                elif topic.endswith("#preset"):
                    for name in ("Model","Monitoring","Debug"):
                        self.assertIn(name,section)
                elif topic.endswith("#open"):
                    self.assertIn("Recent Configs", section)

    def test_watch_placement(self):
        form = gui_commands.FORM
        actions = gui_commands.form_entries(form, (ROOT/form).read_text(encoding="utf-8-sig"))
        self.assertEqual([r["placements"] for r in actions if r["name"] == "actionWatchWindow"],
                         [["menuWindow"]])
        path = gui_commands.WATCH_HOST
        source = (ROOT/path).read_text(encoding="utf-8-sig")
        placement = "addAction(ui->actionWatchWindow);"
        self.assertEqual(source.count(placement), 1)
        for replacement in ("", placement * 2, "menu->" + placement, "// " + placement,
                            "addAction(ui->actionImagesFromWindow);", placement + 'addAction("New");',
                            placement + "addAction(ui->actionImagesFromWindow);"):
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                window_entries(path, source.replace(placement, replacement))

    def test_unknown_dynamic_action_is_not_a_recent_project(self):
        path = gui_commands.WATCH_HOST
        source = "QAction* action = menu->addAction(otherTitle);"
        row, = gui_commands.cpp_entries(path, source, Counter())
        with self.assertRaisesRegex(ValueError, "missing identifier"):
            help_commands.identity(row, help_commands.Unit(path, source))

    def test_substitutions(self):
        for key in self.topics:
            other = "theme" if self.topics[key].endswith("#layout") else "layout"
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_map({**self.topics,key:"designer.html#"+other}, self.actual)

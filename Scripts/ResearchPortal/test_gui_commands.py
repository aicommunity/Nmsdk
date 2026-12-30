"""Regression and negative controls for the Qt command inventory. No application launch."""
from copy import deepcopy
from collections import Counter
import json
from pathlib import Path
import unittest

import gui_commands as commands

ROOT = Path(__file__).resolve().parents[2]
CHECKS = ROOT / "Docs/ResearchPortal/GuiCommandChecks.json"


@unittest.skipUnless(all((ROOT / path / ".git").exists() for path in
                        (".", "Rdk", "Libraries/Nmsdk-PulseLib", "Bin")), "Git histories required")
class GuiCommands(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = commands.build(ROOT)
        cls.expected = json.loads(CHECKS.read_bytes())

    def test_pinned_inventory(self):
        commands.verify(self.report, self.expected)
        self.assertEqual(self.expected["sites"], sum(self.expected["kinds"].values()))
        self.assertEqual(set(self.expected["windows"]), set(commands.WINDOWS))

    def test_placements_not_counted_twice(self):
        start, = (r for r in self.report["sites"] if r["name"] == "actionStart")
        self.assertEqual(set(start["placements"]), {"menuCalculate", "mainToolBar"})

    def test_command_injected_into_other_window(self):
        action, = (r for r in self.report["sites"] if r["name"] == "neuronLabCopy")
        self.assertEqual(action["windows"], ["designer"])

    def test_missing_essential_command(self):
        rows = [r for r in self.report["sites"] if r["name"] != "startSeries"]
        with self.assertRaisesRegex(ValueError, "missing or duplicate"):
            commands.coverage(rows)

    def test_same_count_different_command(self):
        modified = deepcopy(self.report)
        row = next(r for r in modified["sites"] if r["name"] == "copyCitation")
        row["label"] = "Изменённая подпись"
        with self.assertRaisesRegex(ValueError, "rows differ"):
            commands.verify(modified, self.expected)

    def test_duplicate_position(self):
        rows = self.report["sites"]
        with self.assertRaises(ValueError):
            commands.coverage([*rows, rows[0]])

    def test_unknown_placement(self):
        xml = '<ui><widget class="QMenu" name="menu"><addaction name="lost"/></widget></ui>'
        with self.assertRaisesRegex(ValueError, "unresolved"):
            list(commands.form_entries("form.ui", xml))

    def test_duplicate_action(self):
        xml = '<ui><action name="same"/><action name="same"/></ui>'
        with self.assertRaises(ValueError):
            list(commands.form_entries("form.ui", xml))

    def test_nested_callbacks_and_comments(self):
        cpp = '''// menu->addAction("comment")
            auto ignored = R"(menu->addAction("text"))";
            /* button(row, "unused", &fn); */
            button(row, trLab("Сохранить, закрыть", "Save"), [=]{
                callback({1, 2}, nested(")", 3)); }, "save");
            menu->addAction(caption, this, [a,b]{ execute(a,b); });'''
        rows = list(commands.cpp_entries("NeuronLabWorkspace.cpp", cpp, Counter()))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["label"], "Сохранить, закрыть")
        self.assertEqual(rows[0]["name"], "save")
        self.assertEqual(rows[0]["line"], 4)
        self.assertEqual(rows[1]["kind"], "dynamic")

    def test_unclosed_call(self):
        with self.assertRaisesRegex(ValueError, "unterminated"):
            list(commands.cpp_entries("input.cpp", 'menu->addAction("Open"', Counter()))

    def test_missing_key_binding(self):
        rows = deepcopy(self.report["sites"])
        next(r for r in rows if r["kind"] == "shortcut")["shortcut"] = None
        with self.assertRaisesRegex(ValueError, "shortcut missing"):
            commands.coverage(rows)

    def test_missing_guide_command(self):
        rows = [r for r in self.report["sites"] if r["name"] != "configureSeries"]
        with self.assertRaisesRegex(ValueError, "guide target"):
            commands.link_guides(ROOT, dict(self.expected["revisions"]), rows)


if __name__ == "__main__":
    unittest.main()

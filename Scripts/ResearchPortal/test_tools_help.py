"""Static contract for the five auxiliary Designer forms and their plot controls."""
from collections import Counter
import json
from pathlib import Path
import re
import unittest
from xml.etree import ElementTree as ET

from gui_commands import LEX
from guide_bundle import Body
from inventory import check_content, json_object


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT
QT = Path("Rdk/GUI/Qt")
FORMS = dict(UClassesListWidget=4, UCreateConfigurationWizardWidget=2, UImagesWidget=9,
             UTableInfo=4, UWatch=9)
PAGES = ("classes-list-widget", "configuration-wizard", "images-widget",
         "profiling-widget", "watch-window", "graph-widget")


def flat(s):
    return "".join(m[0] for m in LEX.finditer(s) if not m[0].startswith(("//", "/*")))


def assignments(code):
    return Counter((topic, tuple(items.split(","))) for topic, items in re.findall(
        r'UContextHelp::assign\("([^"]+)",\{([^}]+)\}\);', code))


class ToolsHelp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.topics = json.loads((ROOT/"Tests/Integration/GUI/ToolsHelpTopics.json").read_bytes(),
                                object_pairs_hook=json_object)
        cls.code = {key: flat((ROOT/QT/(key+".cpp")).read_text(encoding="utf-8-sig"))
                    for key in cls.topics}
        cls.bound = {key: [e for _, names in groups for e in names] for key, groups in cls.topics.items()}

    def check_bindings(self, key, code):
        expected = Counter((topic, tuple(names)) for topic, names in self.topics[key])
        actual = assignments(code)
        if key == "UGEngineControlWidget":  # shared with the main Designer registry
            self.assertFalse(expected - actual)
        else:
            self.assertEqual(expected, actual, key)

    def test_control_map(self):
        self.assertEqual(len(self.code), 12)
        self.assertEqual(sum(map(len, self.bound.values())), 244)
        for key, code in self.code.items():
            self.check_bindings(key, code)
        engine = self.code["UGEngineControlWidget"]
        for var, topic in [("imagesVector", "images-widget.html#source"),
                           ("watchesVector", "watch-window.html#layout")]:
            self.assertRegex(engine, var+r'\.push_back\([^;]+\);UContextHelp::assign\("'+
                             re.escape(topic)+r'",\{'+var+r'\.back\(\)\}\);')
        self.assertRegex(engine, r'watchWindow=newUWatch\([^;]+;[^{}]*'
                         r'UContextHelp::assign\("watch-window.html#tabs",\{watchWindow\}\);')

    def test_paired_watch_navigation(self):
        for key, action in (("UWatch", "back"), ("UGEngineControlWidget", "ui->actionWatchWindow")):
            code = self.code[key]
            self.assertIn(action + "->setShortcut(QKeySequence(Qt::Key_F6));", code)
            self.assertIn(action + "->setShortcutContext(Qt::WindowShortcut);", code)
            self.assertIn(action + "->setAutoRepeat(false);", code)
        self.assertIn("back", self.bound["UWatch"])
        self.assertIn("connect(back,&QAction::triggered,designer,", self.code["UWatch"])

    def test_locales_and_links(self):
        both = []
        for lang in ("ru", "en"):
            targets = {}
            links = []
            for name in PAGES:
                file = name+".html"
                text = (ROOT/"Bin/Help"/lang/file).read_text(encoding="utf-8-sig")
                check_content(text)
                parsed = Body(file, text)
                targets[file] = set(parsed.page.anchors)
                self.assertEqual(len(targets[file]), len(parsed.page.anchors))
                links.extend(parsed.links)
                if name == "graph-widget":
                    for label in ("Output[0]", "Output[1]", "Output[2]", "Auto-scale Y",
                                  "Y shift", "Restore Axes", "Track", "X range / window, s"):
                        self.assertIn(label, text)
            for name, anchor in links:
                file = name+".html"
                if file in targets:
                    if anchor:
                        self.assertIn(anchor, targets[file], file)
                else:
                    path = SOURCE/"Bin/Help"/lang/file
                    self.assertTrue(path.is_file(), file)
                    if anchor:
                        self.assertIn('<a name="'+anchor+'">', path.read_text(encoding="utf-8-sig"))
            for groups in self.topics.values():
                for address, _ in groups:
                    file, anchor = address.split("#")
                    self.assertIn(anchor, targets[file], address)
            self.assertIn("sources", targets["watch-window.html"])
            both.append(targets)
        self.assertEqual(*both)

    def test_form_actions(self):
        for key, count in FORMS.items():
            root = ET.parse(SOURCE/QT/(key+".ui"))
            code = self.code[key]
            declared = [n.get("name") for n in root.iter("action")]
            self.assertEqual(len(declared), count, key)
            names = {n.get("name") for n in root.iter("widget")} | set(declared)
            for obj in self.bound[key]:
                if obj.startswith("ui->"):
                    self.assertIn(obj[4:].split("->")[0], names, key)
            mounted = [a.get("name") for a in root.iter("addaction")]
            for action in declared:
                ref = "ui->"+action
                if key == "UCreateConfigurationWizardWidget":
                    # The two unused actions are not the debug check boxes.
                    self.assertIn(action, ("actionSelectDebugEvents", "actionSelectDebugEventsChannel"))
                    self.assertNotIn(action, mounted)
                    self.assertNotIn(ref, code)
                    self.assertNotIn("on_"+action, code)
                    self.assertFalse(root.findall(".//connection[sender='"+action+"']"))
                    continue
                self.assertEqual(self.bound[key].count(ref), 1, action)
                if key == "UWatch":
                    self.assertIn(action, mounted)
                    self.assertIn("::on_"+action+"_triggered(", code)
                else:
                    self.assertIn("addAction("+ref+");", code)
                    match = re.search(r"connect\("+ref+r",SIGNAL\(triggered\((?:bool)?\)\),this,SLOT\((\w+)\(\)\)\)", code)
                    self.assertIsNotNone(match, action)
                    self.assertIn("::"+match[1]+"(", code)
        wizard = self.code["UCreateConfigurationWizardWidget"]
        for suffix, handler in (("", "selectDebugEvents"), ("_2", "selectDebugEventsChannel")):
            for event in ("Calc", "Reset", "Properties", "Parameters", "States", "Inputs", "Outputs"):
                name = "ui->checkBoxDebugSysEvents"+event+suffix
                self.assertIn(name, self.bound["UCreateConfigurationWizardWidget"])
                self.assertIn("connect("+name+",SIGNAL(stateChanged(int)),this,SLOT("+handler+"(int)))", wizard)
            self.assertIn("::on_checkBoxDebugSysEventsNone"+suffix+"_clicked()", wizard)

    def test_routing_lifetime(self):
        images = self.code["UImagesWidget"]
        self.assertIn("item=selectedImage;if(!item)return;item->setCalcChannel(", images)
        self.assertEqual(images.count("if(selectedImage==forDelete)selectedImage=nullptr;deleteforDelete;"), 3)
        table = self.code["UTableInfo"]
        self.assertIn("ui->tableWidget->setColumnCount(7);", table)
        self.assertIn("setItem(i,6,newQTableWidgetItem(QString::number(cI->second.AvgInterval*1000)))", table)
        self.assertEqual(table.count("if(!application||!application->GetProjectOpenFlag())return;"), 6)
        self.assertEqual(table.count("if(!pefromance)return;pefromance->"), 3)
        self.assertIn("if(pefromance)pefromance->AddAllComponents(componentName);", table)
        classes = self.code["UClassesListWidget"]
        add = classes[classes.index("::AddNewClass("):classes.index("ModelScheme->GetLongName()")]
        self.assertIn("if(!ModelScheme){", add)
        self.assertIn("notice->exec();deletenotice.data();", add)
        self.assertIn("return;}RDK::", add)
        self.assertEqual(classes.count(":QDialog(pwgt)"), 3)
        self.assertEqual(classes.count("delete" + "dialog.data();"), 5)
        self.assertEqual(len(re.findall(r'QPointer<\w+>dialog=new\w+Dialog\([^;]*this\);'
                                        r'UContextHelp::assign\("classes-list-widget.html#(?:libraries|classes)",'
                                        r'\{dialog.data\(\)\}\);', classes)), 5)
        chart = self.code["UWatchChart"]
        self.assertIn("connect(menu,&QMenu::aboutToHide,menu,&QObject::deleteLater);", chart)
        self.assertEqual(len(re.findall(r"newQAction\(tr\([^;]*?\),menu\);", chart)), 11)
        self.assertLess(chart.index("restoreAxesAction=newQAction"), chart.index("{restoreAxesAction}"))

    def test_frequency_units(self):
        wizard = ET.parse(SOURCE/QT/"UCreateConfigurationWizardWidget.ui")
        for key, label in (("groupBox_7", "Model frequency (Hz)"), ("label_6", "Global"), ("label_5", "Default"),
                           ("groupBox_15", "Time limits"), ("labelMaxIter", "Max model time (s), 0 = unlimited"),
                           ("labelMinInterstep", "Min interstep interval (ms)")):
            self.assertIn(label, [node.text for node in wizard.findall(f".//widget[@name='{key}']/property/string")])
        for option in ("GlobalTimeStep", "DefaultTimeStep"):
            self.assertIn(option+",value.toInt()", self.code["UCreateConfigurationWizardWidget"])
        engine = SOURCE/"Rdk/Core/Engine"
        self.assertIn("Time.IncreaseModelTimeByStep(GetModel()->GetTimeStep())",
                      flat((engine/"UEnvironment.cpp").read_text(encoding="utf-8-sig")))
        time = flat((engine/"UTime.cpp").read_text(encoding="utf-8-sig"))
        for step in ("IncreaseModelTime(1000000/step)", "Time+=Phase/step;", "Phase+=1000000;"):
            self.assertIn(step, time)
        fig = SOURCE/"Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5"
        project = (fig/"project.ini").read_text(encoding="utf-8-sig", errors="replace")
        for key in ("GlobalTimeStep", "DefaultTimeStep"):
            self.assertEqual(re.findall(fr"<{key}>(.*?)</{key}>", project), ["8000"])
        for lang, period in (("ru", "0,125"), ("en", "0.125")):
            text = (ROOT/"Bin/Help"/lang/"configuration-wizard.html").read_text(encoding="utf-8-sig")
            for label in ("8000", period, "1/f"):
                self.assertIn(label, text)

    def test_tab_labels(self):
        for number, (ru, en) in enumerate((("Имена", "Names"), ("Библиотеки", "Libraries"), ("Правка", "Edit"))):
            self.assertIn(f'setTabText({number},ru?"{ru}":"{en}")', self.code["UClassesListWidget"])
            for lang, title in (("ru", ru), ("en", en)):
                text = (ROOT/"Bin/Help"/lang/"classes-list-widget.html").read_text(encoding="utf-8-sig")
                self.assertIn(f"<b>{title}</b>", text)

    def test_dynamic_actions(self):
        for name, count in (("UWatchChart", 16), ("UWatchTab", 5), ("Plot/PlotSettingsSidePanel", 9)):
            code = self.code[name]
            actions = re.findall(r"(\w+)=(?:newQAction\(|\w+(?:->|\.)addAction\()", code)
            self.assertEqual(len(actions), count, name)
            for action in actions:
                self.assertIn(action, self.bound[name], name)
                self.assertIn("connect("+action+",&QAction::triggered,", code)
            if name == "UWatchChart":
                self.assertCountEqual(actions[5:], re.findall(r"menu->addAction\((\w+)\);", code))
        code = self.code["UClassesListWidget"]
        self.assertEqual(code.count("addAction(action_display_class_description)"), 2)
        self.assertIn("SLOT(actionShowClassDescription())", code)
        self.assertIn("action_display_class_description", self.bound["UClassesListWidget"])
        self.assertIn("m_legacyAction->setVisible(!m_legacyRows.isEmpty())", self.code["UWatch"])
        self.assertIn("m_legacyAction", self.bound["UWatch"])

    def test_stale_and_commented_bindings_fail(self):
        key = "UWatchChart"
        code = self.code[key]
        changed = code.replace("graph-widget.html#quick", "graph-widget.html#axes")
        for bad in (changed, flat("/*"+code+"*/")):
            with self.assertRaises(AssertionError):
                self.check_bindings(key, bad)


if __name__ == "__main__":
    unittest.main()

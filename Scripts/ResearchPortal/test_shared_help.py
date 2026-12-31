"""Verify the shared toolbar, scenario, catalogue and help actions in their respective workspaces."""
from collections import Counter
import json
from pathlib import Path
import unittest

import gui_commands as g
import help_commands as cc
from inventory import check_content, json_object, require
from guide_bundle import ROOT
from test_guide_bundle import Targets


QT = "Rdk/GUI/Qt/"
APP = "App/NeuroModeler/"
PULSE = "Libraries/Nmsdk-PulseLib/GUI/Qt/"
GUI = "Tests/Integration/GUI/"
SCOPES = {"designer": ("index.html#mode", "index.html#manual"),
          "neuron-lab": ("neuron-lab.html#mode", "neuron-lab.html#help"),
          "structural-training": ("training-controls.html#navigation", "training-controls.html#navigation")}


def topic(window, stem):
    if stem == "ExperimentCatalog":
        return "training.html#catalog" if window == "structural-training" else "neuron-lab.html#catalog"
    if stem == "ExperimentComparison":
        return "training-results.html#archive"
    return SCOPES[window][stem == "UHelpWindow"]


def verify_files(texts):
    # Check the receiver, not just the occurrence of a destination in the same file.
    patterns = {
        "ScenarioLauncher": [
            'if(owner=="neuron-lab")returnQStringLiteral("neuron-lab.html#mode");',
            'if(owner=="structural-training")returnQStringLiteral("training-controls.html#navigation");',
            'returnQStringLiteral("index.html#mode");', 'topic=modeHelp(parent?active:QString{});',
            'open->setProperty("helpTopic",topic);remember->setProperty("helpTopic",topic);',
            'card->setProperty("helpTopic",topic);', 'constautotopic=modeHelp(id);',
            'action->setObjectName("switch-"+d.id);action->setProperty("helpTopic",topic);',
            'chooser->setProperty("helpTopic",topic);', 'dark->setProperty("helpTopic",topic);',
            'action=startup->addAction(title);action->setProperty("helpTopic",topic);',
            'action=langMenu->addAction(title);action->setProperty("helpTopic",topic);',
            'if(!dlg.parentWidget()&&installStartupHelp)installStartupHelp(dlg);'],
        "main": ['controller.installStartupHelp=[&application](QDialog&dialog){',
                 'newUContextHelp(&dialog,&application,"index.html",scenarios::local("ru","en"));'],
        "UiDensity": ['ownerTopic=view->menuAction()->property("helpTopic").toString();',
                      'topic=ownerTopic.isEmpty()?QStringLiteral("index.html#mode"):ownerTopic;',
                      'action=menu->addAction(labels[i]);action->setProperty("helpTopic",topic);'],
        "ExperimentCatalog": ['topic=objectName()=="trainingHome"?QStringLiteral("training.html#catalog"):'
                              'QStringLiteral("neuron-lab.html#catalog");',
                              'for(auto*command:{c.copy,openHist,c.explore,c.favourite})'
                              'command->setProperty("helpTopic",topic);'],
        "ExperimentComparison": [
            'save->setProperty("helpTopic","training-results.html#archive");connect(save,',
            'enlarge->setProperty("helpTopic","training-results.html#archive");',
            'QDialogdialog(this);dialog.setProperty("helpTopic","training-results.html#archive");'],
        "UContextHelp": ['window=newUHelpWindow(host,app,home);','if(qobject_cast<UHelpWindow*>(w))returnfalse;'],
        "UHelpWindow": [
            'if(page=="neuron-lab.html")m_commandTopic=QStringLiteral("neuron-lab.html#help");',
            'elseif(page=="training.html")m_commandTopic=QStringLiteral("training-controls.html#navigation");',
            'elsem_commandTopic=QStringLiteral("index.html#manual");',
            'control->setProperty("helpTopic",m_commandTopic);control->installEventFilter(this);',
            'for(auto*button:{m_homeButton,m_backButton,m_forwardButton,m_languageButton})bindCommand(button);',
            'bindCommand(m_searchEdit);','find->setProperty("helpTopic",m_commandTopic);connect(find,',
            'for(auto*button:{fit,normal,smaller,larger}){bindCommand(button);',
            'if(m_currentTopic!=m_commandTopic)showHelp(m_commandTopic);',
            'key->key()==Qt::Key_F1&&key->modifiers()==Qt::NoModifier'],
        "NeuronLabMainWindow": [
            'view->menuAction()->setProperty("helpTopic","neuron-lab.html#mode");'
            'Gui::UiDensityController::instance()->addMenu(view,russian());',
            'auto&c=catalog;', 'c.setup(labScenario().title,prefs,*this,*this,russian());',
            'newUContextHelp(this,nullptr,"neuron-lab.html"'],
        "StructuralTrainingMainWindow": [
            'view->menuAction()->setProperty("helpTopic","training-controls.html#navigation");'
            'NMSDK::Gui::UiDensityController::instance()->addMenu(view,',
            'home=newexperiments::ExperimentHomeWidget;home->setObjectName("trainingHome");',
            'home->setup(trainingScenario().title,browserSettings,library,*this,',
            'newUContextHelp(this,&app,"training.html"'],
        "StructuralTrainingWorkspace": ['runsComparison=newexperiments::ExperimentComparisonWidget('],
        "HistoricalReplay": ['comparisonPage=newexperiments::ExperimentComparisonWidget('],
        "UGEngineControlWidget": ['density->addMenu(view,false);','newUContextHelp(this,application,"index.html",language);'],
    }
    for stem, required in patterns.items():
        for part in required:
            require(part in texts[stem], f"{stem} missing binding {part}")

class SharedHelpBindings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mapping = json.loads((ROOT/GUI/"SharedHelpTopics.json").read_bytes(), object_pairs_hook=json_object)
        cls.texts = {}
        cls.commands = {}
        paths = {APP+"ScenarioLauncher.cpp", QT+"UiDensity.cpp", QT+"UHelpWindow.cpp",
                 QT+"ExperimentCatalog/ExperimentCatalog.cpp", QT+"ExperimentCatalog/ExperimentComparison.cpp"}
        refs = {APP+"main.cpp", QT+"UContextHelp.h", QT+"UGEngineControlWidget.cpp", PULSE+"NeuronLab/NeuronLabMainWindow.cpp"}
        refs.update(PULSE+"StructuralTraining/"+name+".cpp" for name in
                    ("StructuralTrainingMainWindow", "StructuralTrainingWorkspace", "HistoricalReplay"))
        for path in sorted(paths | refs):
            text = (ROOT/path).read_text(encoding="utf-8-sig")
            unit = cc.Unit(path, text)
            stem = Path(path).stem
            cls.texts[stem] = "".join(unit.tokens)
            if path in paths:
                for row in g.cpp_entries(path, text, Counter()):
                    key = cc.identity(row, unit)[0]
                    require(key not in cls.commands, "duplicate shared entry "+key)
                    cls.commands[key] = (stem, g.WINDOWS if stem in {"UHelpWindow", "UiDensity"} else row["windows"])

    def test_map(self):
        check_content(json.dumps(self.mapping, ensure_ascii=False))
        self.assertEqual(len(self.commands), 25)
        self.assertEqual({w: len(t) for w, t in self.mapping.items()},
                         {"designer": 18, "neuron-lab": 23, "structural-training": 25})
        for window, targets in self.mapping.items():
            expected = {key:topic(window, stem) for key, (stem, windows) in self.commands.items() if window in windows}
            self.assertEqual(targets, expected)
            for name in set(targets.values()):
                filename, anchor = name.split("#")
                for lang in ("ru", "en"):
                    self.assertIn(anchor, Targets(ROOT/"Bin/Help"/lang/filename).names)

    def test_receivers(self):
        verify_files(self.texts)

    def test_faults(self):
        texts = self.texts
        for stem, old in [("ScenarioLauncher",'open->'), ("ScenarioLauncher",'action=langMenu->'),
                          ("ScenarioLauncher",'action=startup->'), ("ExperimentCatalog",'openHist,'),
                          ("ExperimentComparison",'save->'), ("ExperimentComparison",'enlarge->'),
                          ("ExperimentComparison",'dialog.setProperty'), ("UHelpWindow",'normal,'),
                          ("UHelpWindow",'m_languageButton}'), ("UHelpWindow",'find->setProperty'),
                          ("UHelpWindow",'bindCommand(m_searchEdit)'), ("UiDensity",'action=menu->'),
                          ("UContextHelp",'host,app,home'), ("main",'installStartupHelp')]:
            with self.subTest(stem=stem, original=old), self.assertRaises(ValueError):
                verify_files({**texts, stem: texts[stem].replace(old, "broken")})

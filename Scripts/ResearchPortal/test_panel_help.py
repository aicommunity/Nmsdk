"""Static contract for the status panel, log and diagram overview. No GUI or project execution."""
import re
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

BASE = Path(__file__).resolve().parents[2]
ROOT = BASE
if __name__ == "__main__" and "--root" in sys.argv:
    i = sys.argv.index("--root")
    ROOT = Path(sys.argv[i+1]).resolve()
    del sys.argv[i:i+2]
    sys.path.insert(0,str(ROOT/"Scripts/ResearchPortal"))

from guide_bundle import Body
from help_commands import scrub
from inventory import require

RDK = ROOT/"Rdk"
QT = RDK/"GUI/Qt"
SECTIONS = {"status-panel": ("timing","updates","messages","autosave"),
            "logger-widget": ("filter","scroll","history","export","clear"),
            "draw-engine-widget": ("workspace","view","connections","exercise")}


def load(path):
    return path.read_text(encoding="utf-8-sig")


def code(path):
    return "".join(m[0] for m in scrub(load(path)))


def page(language, name):
    key = Path("Bin/Help")/language/(name+".html")
    return load(BASE/key if (BASE/key).is_file() else ROOT/key)


def check_pages(language, entries):
    for name, body in entries.items():
        anchors = re.findall(r'<h2><a name="([^"]+)"></a>',body)
        require(tuple(anchors) == SECTIONS[name], name+" sections")
        if language=="ru":
            Body(name+".html",body)
        for tag in re.findall(r'href="([^"]+\.html(?:#[^"]+)?)"',body):
            slug,_,fragment = tag.partition("#")
            target = page(language,slug[:-5])
            require(not fragment or target.count('name="'+fragment+'"')==1, "Broken topic "+tag)
    status, log, diagram = (entries[k] for k in SECTIONS)
    for doc, labels in [
        (status,("Studio", "Time","Step","Fps","MT","RT","RT Coeff","Objects",
                 "Show debug messages","Detailed log","Autosave states","Autosave project")),
        (log,("Window → Logger","Level","Search","Warning","Error","All levels","Debug",
              "Pause scroll","Export…","Clear")),
        (diagram,("Scheme","Ctrl+F","Ctrl+0","Reset zoom","Component classes","View/Break link",
                   "PGenerator","Output","IaF","CSNM","Input","Recorder","InputMatrixData"))]:
        require(all("<b>"+label+"</b>" in doc for label in labels),"Missing control or signal")
    require("2000" in log and "200 " in log and "200 " in status,"Timing and retention")
    for doc, ru, en in [
        (status,"сохраняется при закрытии","saves the project on close"),
        (status,"этой панели скрыты","hidden on this panel"),
        (status,"только до закрытия","until this project closes"),
        (log,"приём сообщений продолжаются","message collection continue"),
        (log,"текст после фильтрации","text after filtering"),
        (log,"всю историю","entire history"),
        (diagram,"Переключателя на прежний вид схемы в этом окне нет","no switch to a legacy view")]:
        require((ru if language=="ru" else en) in doc, "Check actual behaviour of "+ru)
    samples = ("0,002","0,005") if language=="ru" else ("0.002","0.005")
    require(all(v in status for v in samples) and "500" in status, "Performance example")


class PanelHelp(unittest.TestCase):
    def evidence(self, path, *marks):
        content = code(path)
        for fragment in marks:
            self.assertIn(fragment, content, path.name+" missing "+fragment)
        return content

    def test_languages(self):
        for lang in ("ru","en"):
            check_pages(lang,{slug:page(lang,slug) for slug in SECTIONS})

    def test_wrong_claims(self):
        for slug,source,repl in [("status-panel","сохраняется при закрытии","сохраняется каждые 200 мс"),
                                 ("logger-widget","текст после фильтрации","текст до фильтрации"),
                                 ("draw-engine-widget","InputMatrixData","Output")]:
            data = {k:page("ru",k) for k in SECTIONS}
            data[slug] = data[slug].replace(source,repl)
            with self.assertRaises(ValueError):
                check_pages("ru",data)

    def test_status(self):
        source = self.evidence(QT/"UStatusPanel.cpp",
            "UpdateInterval=200;", "Core_GetSelectedChannelIndex()", "if(calcMod==1)",
            "snapshot->Components.size()", "Storage_CalcNumObjects()", "MLog_SetDebugMode(i,config.DebugMode)",
            "if(changed&&application->SaveProjectConfig())return;",
            'lastSaveStatus(*application)=="disk_conflict"', "if(conflict&&!checked)")
        ui = ET.parse(QT/"UStatusPanel.ui")
        labels = {w.get("name"):w.findtext("./property[@name='text']/string")
                  for w in ui.findall(".//widget[@class='QCheckBox']")}
        hidden = {v for k,v in labels.items() if "ui->"+k+"->hide()" in source}
        self.assertEqual(hidden,{"Detailed log","Autosave states"})
        self.assertEqual(set(labels.values())-hidden,{"Show debug messages","Autosave project"})
        self.evidence(QT/"UGEngineControlWidget.cpp", "statusBar()->setVisible(visible)",
                      'UContextHelp::assign("status-panel.html",{statusPanel})')
        self.evidence(QT/"UGuiShellController.cpp", "GuiShellPreset::ControlBar){setHostChromeVisible(false)")
        self.evidence(RDK/"Core/Application/UApplication.cpp",
                      "if(config.ProjectAutoSaveFlag&&!SaveProject())returnfalse;",
                      "files.stage(ProjectPath+ProjectFileName)")
        self.evidence(RDK/"Core/Application/UChannelProfiler.cpp",
                      "integral_perf.FullFps=1.0/avg_full_step", "integral_perf.ModelFps=1.0/model_perf.AvgDuration",
                      "avg_full_step=model_perf.AvgDuration+other_perf.AvgDuration",
                      'string("Time: ")+str_real_time','sntoa(integral_perf.FullFps,1)+string("/")+sntoa(integral_perf.ModelFps,1)')
        self.evidence(RDK/"Core/Engine/UEnvironment.cpp","returnRTModelCalcTime/(double(LastDuration)/1000.0)")

    def test_log(self):
        self.evidence(QT/"ULoggerWidget.h","m_maxBlocks=2000")
        log = self.evidence(QT/"ULoggerWidget.cpp",
            "updateTimer->setInterval(200)", "textEdit->setMaximumBlockCount(m_maxBlocks)",
            "log_level!=want", "Qt::CaseInsensitive","m_history.clear()", "out<<textEdit->toPlainText()",
            "pauseScroll->isChecked()&&countAsNew", "m_pendingWhilePaused=pendingCount;")
        add = log.split("ULoggerWidget::AddString(",1)[1].split("ULoggerWidget::rebuildFilteredLog(",1)[0]
        self.assertLess(add.index("m_history.push_back"),add.index("!passesFilters"))
        self.assertLess(add.index("!passesFilters"),add.index("appendVisibleString"))

    def test_diagram_and_example(self):
        host = self.evidence(QT/"UGEngineControlWidget.cpp",
                             "newUModernDiagramContainerWidget(this,application)",'setWindowTitle("Scheme")')
        self.assertNotIn("newUDrawEngineWidget(",host)
        self.evidence(QT/"UModernDiagramWidget.cpp",'"Ctrl+0"','"Ctrl+F"')
        self.evidence(QT/"UModernDiagramContextMenu.cpp",'"View/Break link"')
        model = ET.parse(ROOT/"Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5/Model_00.xml")
        links = [e for e in model.findall("./Model/Links/elem") if e.findtext("Item")=="PGenerator"
                 and e.find("Item").get("Name")=="Output"]
        self.assertEqual(len(links),1)
        self.assertCountEqual([(e.text,e.get("Name")) for e in links[0].findall("Connector")],
                              [("IaF","Input"),("CSNM","Input"),("Recorder","InputMatrixData")])


if __name__=="__main__":
    unittest.main()

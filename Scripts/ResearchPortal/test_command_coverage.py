"""Rebuild the Designer, Neuron Lab and Structural Training action/guide matrix."""
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest
from xml.etree import ElementTree as ET

import gui_commands as g
import help_commands as cc
from guide_bundle import ROOT
from inventory import check_content, json_object, require, unique
from test_guide_bundle import Targets
import test_diagram_help as diagram
import test_form_declarations as declarations
import test_lab_help as lab
import test_shared_help as shared
import test_training_help as training
import test_window_help as window_help

QT = "Rdk/GUI/Qt/"
APP = "App/NeuroModeler/"
GUI = ROOT/"Tests/Integration/GUI"
DIALOGS = [APP+name+"Dialog.cpp" for name in ("ApplicationRun", "NativeQueue")]
COMMON = [QT+name+".cpp" for name in ("UHelpWindow", "UiDensity")]
ENGINE = QT+"UGEngineControlWidget.cpp"
CHANNELS = cc.CHANNEL+".ui"
OWNER = {g.FORM: ENGINE, CHANNELS: cc.CHANNEL+".cpp"}
SHARED = {"UHelpWindow", "UiDensity", "ScenarioLauncher", "ExperimentCatalog", "ExperimentComparison"}
# SHA-256 of compact sorted [window, source, key] triples from the 408 reviewed
# registrations. Independent of line numbers, translations and source ordering.
REFERENCE = "6446aae29de519251a09e2c7188908411cadbaf3e6309419e01e74a4196b497f"
SIZES = {"Design":45, "Diagram":38, "Window":26, "Run":31, "Shared":66, "Lab":92, "Training":78}


def fingerprint(rows):
    triples = sorted([r["window"], r["source"], r["key"]] for r in rows)
    return sha256(json.dumps(triples, ensure_ascii=False, separators=(",",":")).encode()).hexdigest()


def sources():
    files = {g.MAIN, g.LAUNCHER, *DIALOGS, *COMMON, CHANNELS, OWNER[CHANNELS],
             QT+"UContextHelp.h", APP+"DesignerCommands.cpp", QT+"ProjectDecisionDialog.h"}
    for folder in (QT, lab.LAB, training.TRAIN):
        for f in (ROOT/folder).rglob("*"):
            if f.suffix not in {".cpp",".h",".ui"}:
                continue
            if folder == QT and f.stem not in g.DESIGNER_FILES and "ExperimentCatalog" not in f.parts:
                continue
            files.add(f.relative_to(ROOT).as_posix())
    return {f:(ROOT/f).read_text(encoding="utf-8-sig") for f in sorted(files)}


def run_dialog(path, text, unit):
    """Match both button factories and the transient confirmation dialog."""
    tokens = unit.tokens
    flat = "".join(tokens)
    names = {}
    for pattern in (r'(?:(\w+)(?:->|\.))?setObjectName\("(nm\w+)"\)',
                    r'(\w+)=(?:editor|button|label|add)\((?:\w+,)?"(nm\w+)"'):
        for var, name in re.findall(pattern, flat):
            require((var or "this") not in names, "repeated receiver "+var)
            names[var or "this"] = name
    unique(names.values(), path+" controls")
    topics = {}
    for anchor, group in re.findall(r'run_help::topic\("([^"]+)",\{([^}]+)\}\);',flat):
        for var in group.split(","):
            key = names[var.lstrip("&")]
            require(key not in topics, "ambiguous "+key)
            topics[key] = "portal-runs.html#"+anchor
    require(set(names.values()) == set(topics), "unbound controls in "+path)
    require("run_help::install(*this);" in flat, "dialog without scope "+path)
    if path == DIALOGS[0]:
        require("run_help::install(panel);" in flat, "confirmation without scope")
    rows = []
    for row in g.cpp_entries(path, text, Counter()):
        if path == DIALOGS[0] and row.get("variable") == "b" and row["api"] == "QPushButton":
            continue  # implementation of add, counted at its call sites
        require(row["name"] and names[row["variable"]] == row["name"], path)
        rows.append(row)
    for api, args, i in unit.calls:
        if api == ("add" if path == DIALOGS[0] else "button"):
            pos = int(api == "add")
            if len(args) <= pos or not args[pos].startswith('"nm'):
                continue
            name = g.literal(args[pos])
            require(tokens[i-1] == "=" and names[tokens[i-2]] == name, "bad button "+name)
        elif api == "addButton" and path == DIALOGS[0]:
            name = names[tokens[i-4]]
        else:
            continue
        rows.append(g.entry(path,text,unit.matches[i].start(),"button",api,name=name))
    return rows, topics


def form(path, text, owner):
    tree = ET.fromstring(text)
    flat = "".join(owner.tokens)
    bound = {}
    for address, names in re.findall(r'UContextHelp::assign\("([^"]+)",\{([^}]+)\}\);',flat):
        for var in names.split(","):
            if var.startswith("ui->"):
                require(var not in bound, "duplicate form binding "+var)
                bound[var] = address
    if path == g.FORM:
        require("ui->actionCopyConfigFolderPath->setEnabled(enabled)" in flat, "lost dynamic availability")
        hints = [bound.get(name, "") for name in
                 ("ui->actionApplicationOptions", "ui->menuBroadcasters->menuAction()")]
        require(hints == ["designer.html#availability"]*2, "disabled menu explanations")
        verify_addresses({"availability":{"menu":hints[0]}})
        declarations.check_xml(tree)
        declarations.check_owner(owner.text)
    for row in g.form_entries(path,text):
        name = row["name"]
        state = "mapped"
        if path == CHANNELS:
            for surface in ("bar","ui->listWidgetChannels"):
                require(f"{surface}->addAction(ui->{name});" in flat, "channel surface "+name)
        elif name in declarations.EXCLUDED:
            state = ("unplaced" if name in declarations.UNPLACED else
                     "disabled" if name in declarations.DISABLED else "hidden")
        row["status"] = state
        row["binding"] = bound.get("ui->"+name, "")
        yield row


def collect(files):
    units = {f:cc.Unit(f,s) for f,s in files.items() if not f.endswith(".ui")}
    shared.verify_files({Path(f).stem:"".join(u.tokens) for f,u in units.items() if f.endswith((".cpp","UContextHelp.h"))})
    run_topics, result = {}, []
    for path,text in files.items():
        stem = Path(path).stem
        unit = units[OWNER.get(path, path)]
        if path in DIALOGS:
            rows, topics = run_dialog(path, text, unit)
            require(not (run_topics.keys() & topics.keys()), "repeated dialog key")
            run_topics.update(topics)
            group = "Run"
        elif path in OWNER:
            rows, group = form(path,text,unit), "Design"
        elif path == OWNER[CHANNELS]:
            # The same seven QActions are placed in two containers.
            rows = list(g.cpp_entries(path,text,Counter()))
            require(len(rows) == 14 and all(r["api"] == "addAction" for r in rows), "review channels")
            continue
        else:
            require(not path.endswith(".ui"), "review new form "+path)
            rows = g.cpp_entries(path,text,Counter())
            group = ("Shared" if stem in SHARED else "Lab" if "/NeuronLab/" in path
                     else "Training" if "/StructuralTraining/" in path
                     else "Diagram" if stem.startswith("UModernDiagram") or stem=="UProjectDescriptionWindow"
                     else "Window")
        for r in rows:
            key, name = cc.identity(r,unit)
            if path == ENGINE and r.get("variable") == "restoreLayout":
                require(r["api"] == "addAction" and r["label"] == "Restore window layout", "restoreLayout changed")
                key = "UGEngineControlWidget::addAction/Restore window layout"
            for window in (g.WINDOWS if path in COMMON else r["windows"]):
                result.append(dict(window=window,source=path,line=r["line"],column=r["column"],
                                   key=key,objectName=name or "",sourceKind=r["kind"],group=group,
                                   status=r.get("status","mapped"),binding=r.get("binding","")))
    return result, run_topics


def load_maps():
    result = {}
    for name in SIZES:
        path = GUI/(name+"HelpTopics.json")
        data = json.loads(path.read_bytes(),object_pairs_hook=json_object)
        check_content(json.dumps(data,ensure_ascii=False))
        result[name] = {k:v["topic"] for k,v in data.items()} if name == "Training" else data
    return result


def verify_addresses(maps):
    targets = set()
    for group, values in maps.items():
        for table in (values.values() if group == "Shared" else (values,)):
            targets.update(table.values())
    for address in sorted(targets):
        require(re.fullmatch(r"[a-z0-9-]+\.html(?:#[a-zA-Z0-9_-]+)?",address), address)
        file, _, anchor = address.partition("#")
        for language in ("ru","en"):
            page = Targets(ROOT/"Bin/Help"/language/file)
            require(not anchor or page.names.count(anchor) == 1, language+" "+address)


def verify_receivers(files, maps, run_topics):
    require(maps["Run"] == run_topics, "run dialog binding changed")
    window_help.check_map(maps["Window"], window_help.bindings()[0])
    page = lab.PAGE
    allowed = {page+"#"+a for a in lab.chapters(ROOT,"ru")}
    for path, text in files.items():
        if "/NeuronLab/" in path:
            lab.bindings(path,text,maps["Lab"],allowed)
        elif "/StructuralTraining/" in path:
            training.bindings(path,text,maps["Training"])
        elif Path(path).stem.startswith("UModernDiagram") or Path(path).stem=="UProjectDescriptionWindow":
            if path.endswith(".cpp"):
                diagram.bindings(path,text,maps["Diagram"])
    main = "".join(m[0] for m in cc.scrub(files[g.MAIN]))
    require("installLabCopyAction(w,application," in main, "lost Designer installation of neuronLabCopy")
    require("designerCommands.install(w,presence," in main and "installNativeQueue(w,presence," in main
            and "newApplicationRunDialog(host," in "".join(m[0] for m in cc.scrub(files[APP+"DesignerCommands.cpp"])),
            "run menus not installed")
    helper = (ROOT/APP/"RunContextHelp.h").read_text(encoding="utf-8-sig")
    flat = "".join(m[0] for m in cc.scrub(helper))
    require('QStringLiteral("portal-runs.html#")+QString::fromLatin1(anchor)' in flat and
            'control->setProperty("helpTopic",address)' in flat, "run help scope")
    verify_addresses(maps)


def matrix(rows, maps, run_topics):
    unique(((r["window"], r["key"]) for r in rows), "window/key")
    sites = Counter((r["source"], r["line"], r["column"]) for r in rows)
    unique(((r["window"], r["source"], r["line"], r["column"]) for r in rows), "window/site")
    require(fingerprint(rows) == REFERENCE, "source/window/key inventory drift")
    require(Counter(sites.values()) == {1:344, 2:5, 3:18}, "changed physical sites")
    require(len({(r["source"],r["line"],r["column"],r["key"]) for r in rows}) == len(sites),
            "different keys share a site")
    require(Counter(r["status"] for r in rows) == {"mapped":376,"disabled":4,"hidden":13,"unplaced":15},
            "availability changed")
    require(set(maps["Shared"]) == set(g.WINDOWS), "workspace keys")
    require(maps["Run"] == run_topics, "run topics and receivers differ")
    active = []
    excluded = []
    consumed = set()
    for r in sorted(rows,key=lambda x:(x["window"],x["source"],x["line"],x["column"])):
        window, key, group = r["window"], r["key"], r["group"]
        shared_key = window if group=="Shared" else ""
        entry = dict(r)
        source_topic = entry.pop("binding")
        entry["topic"] = ""
        entry["table"] = ""
        if r["status"] != "mapped":
            require(r["source"] == g.FORM and key not in maps["Design"], "excluded command registered "+key)
            require(not source_topic or (key=="actionApplicationOptions" and
                                         source_topic=="designer.html#availability"), key+" hidden topic")
            entry["explanation"] = source_topic
            entry["parentMenu"] = "menuBroadcasters" if key in declarations.BROADCASTERS else ""
            excluded.append(entry)
            continue
        slot = (group, shared_key, key)
        require(slot not in consumed, "double claim "+key)
        consumed.add(slot)
        topic = (maps[group][window] if shared_key else maps[group])[key]
        if group == "Design":
            require(source_topic == topic, "form topic "+key)
        if group == "Shared":
            require(topic == shared.topic(window, Path(r["source"]).stem), "shared topic "+key)
        entry["topic"] = topic
        entry["table"] = group+"HelpTopics.json"
        entry["condition"] = ("NMSDK_GUI_PRESENCE" if group=="Run" else
                              "RDK_USE_QT_WEBENGINE" if key in {"UProjectDescriptionWindow::"+v for v in
                                ("m_backButton","m_forwardButton","m_homeButton")} else "")
        active.append(entry)
    require(Counter(r["group"] for r in active) == SIZES, "unexpected manifest count")
    require(Counter(r["window"] for r in active) == dict(zip(g.WINDOWS,(159,114,103))), "wrong window")
    controls = {}
    for group, objects in maps.items():
        by_window = objects if group=="Shared" else {"":objects}
        for window, table in by_window.items():
            for key, topic in table.items():
                if (group,window,key) not in consumed:
                    require(group=="Run", "unmatched "+group+" key "+key)
                    controls[key] = topic
    require(len(controls)==35, "additional run fields")
    return dict(schema=1,publishable=False,identitySha256=REFERENCE,
                counts=dict(rows=len(rows),physicalSites=len(sites),mapped=len(active),excluded=len(excluded),
                            byTable=SIZES,additionalRunFields=len(controls)),
                commands=active,excluded=excluded,runFields=controls,
                disabledHints={"actionApplicationOptions":"designer.html#availability",
                               "menuBroadcasters->menuAction()":"designer.html#availability"})


def checked():
    files = sources()
    rows, receivers = collect(files)
    maps = load_maps()
    report = matrix(rows,maps,receivers)
    verify_receivers(files,maps,receivers)
    return report


class CommandCoverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = sources()
        cls.rows, cls.receivers = collect(cls.files)
        cls.maps = load_maps()

    def test_matrix(self):
        report = matrix(self.rows,self.maps,self.receivers)
        verify_receivers(self.files,self.maps,self.receivers)
        active = report["commands"]
        self.assertEqual(len({(r["source"],r["line"],r["column"]) for r in active}),335)
        self.assertEqual([r["window"] for r in active if r["key"]=="neuronLabCopy"],[g.DESIGN])
        for key in ("pause","step","stop"):
            self.assertCountEqual([r["window"] for r in active if r["key"]==key],[g.LAB,g.TRAIN])

    def test_control_states(self):
        base = ROOT/"Docs/ResearchPortal"
        data = json.loads((base/"CommandHelpEvidence.json").read_bytes(), object_pairs_hook=json_object)
        declarations = json.loads((base/"FormDeclarationEvidence.json").read_bytes(), object_pairs_hook=json_object)
        report = matrix(self.rows, self.maps, self.receivers)
        self.assertEqual(data["reference"], report["identitySha256"])
        self.assertEqual(data["counts"], report["counts"])
        self.assertCountEqual([row["name"] for row in declarations["rows"]],
                              [row["key"] for row in report["excluded"]])
        self.assertEqual((data["scope"],data["coverage"]), ("11.01","partial"))
        self.assertEqual(len(set(data["regression"]["tests"])), 14)
        self.assertIn("ResearchPortal.Guide.DesignActions", data["regression"]["tests"])
        for digest in (data["windows"]["finalDriver"], data["regression"]["logSha256"], data["guideSha256"]):
            self.assertRegex(digest, r"^[0-9a-f]{64}$")
        for trial, count, topics in (("fch01",382,49), ("fch02",390,51)):
            for language in ("ru", "en"):
                record = data["windows"][trial][language]
                self.assertEqual((record["assertions"],record["topics"]), (count,topics))
                self.assertRegex(record["logSha256"], r"^[0-9a-f]{64}$")

    def test_same_size_substitutions(self):
        def reject(entries):
            with self.assertRaises((ValueError, KeyError)):
                matrix(entries,self.maps,self.receivers)
        reject(self.rows[:-1]+[self.rows[0]])
        for key, change in (("neuronLabCopy",dict(window=g.LAB)),
                            ("actionTcpServer",dict(status="mapped")),
                            ("actionStart",dict(source=CHANNELS)),
                            ("actionPause",dict(key="newAction"))):
            reject([dict(r,**change) if r["key"]==key else r for r in self.rows])
        src = next(r for r in self.rows if r["key"]=="actionStart")
        reject([dict(r,line=src["line"],column=src["column"]) if r["key"]=="actionPause" else r
                for r in self.rows])

    def test_wrong_ownership_and_wrong_topics(self):
        for group,key,topic in (("Design","actionClDesc","class-editor.html"),
                                ("Window","actionStart","designer.html#run"),
                                ("Design","actionSaveConfig","designer.html#run"),
                                ("Run","nmApplicationRun","portal-runs.html#queue")):
            maps = {**self.maps,group:{**self.maps[group],key:topic}}
            with self.assertRaises(ValueError,msg=key):
                matrix(self.rows,maps,self.receivers)
        maps = load_maps()
        maps["Shared"][g.LAB]["ScenarioLauncher::open"] = "index.html#mode"
        with self.assertRaises(ValueError):
            matrix(self.rows,maps,self.receivers)

    def test_reassigned_buttons(self):
        path = DIALOGS[0]
        text = re.sub(r"resume_,\s*pause_,\s*close\s*\}", "replay_,pause_,close}", self.files[path])
        self.assertNotEqual(text,self.files[path])
        with self.assertRaises(ValueError):
            run_dialog(path,text,cc.Unit(path,text))


def export(folder):
    report = checked()
    data = json.dumps(report,ensure_ascii=False,indent=2)+"\n"
    check_content(data)
    folder.mkdir(parents=True,exist_ok=False)
    for key in ("commands","excluded"):
        rows = report[key]
        with (folder/(key+".csv")).open("w",encoding="utf-8-sig",newline="") as stream:
            out = csv.DictWriter(stream,fieldnames=list(rows[0]))
            out.writeheader()
            out.writerows(rows)
    (folder/"coverage.json").write_text(data,encoding="utf-8")
    print(json.dumps(report["counts"],sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--out":
        export(Path(sys.argv[2]))
    else:
        unittest.main()

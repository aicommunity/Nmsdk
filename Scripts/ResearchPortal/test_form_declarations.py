"""Independent guard for excluded Designer actions. Standard library only."""
import json
from pathlib import Path
import re
import unittest
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
QT = ROOT / "Rdk/GUI/Qt"
FORM = QT / "UGEngineControllWidget.ui"
OWNER = QT / "UGEngineControlWidget.cpp"
TOPICS = ROOT / "Tests/Integration/GUI/DesignHelpTopics.json"
# Each set is explicit. Changing a single ID must not leave the old totals green.
UNPLACED = set("""actionClassesDescriptio actionCreateModel actionLoadModel actionSaveModel
    actionCaptureVideo actionOpenVideoFile actionOpenImage actionSaveCommonDescriptions
    actionSaveClassesDescriptions actionDeleteLast actionDeleteAll actionImagesFromNewWindow
    actionWatchesFromNewWindow actionCreateSaveMockLibs actionNew_Tab""".split())
TOOLBAR = {"actionReloadParameters", "actionUpdateFromOtherthread", "actionClDesc"}
WINDOW = set("""actionEngineMonitor actionVideoSources actionVideoRegistration
    actionComponentsLinks actionPerformance actionFavoriteInformation actionVASimpleSettings
    actionServerControl actionTcpServer actionFtpTest""".split())
BROADCASTERS = {"actionHttpBroadcasters", "actionTcpBroadcaster", "actionDevLineHttpBroadcaster"}
DISABLED = BROADCASTERS | {"actionApplicationOptions"}
EXCLUDED = UNPLACED | TOOLBAR | WINDOW | DISABLED
SLOTS = {
    "actionCreateSaveMockLibs": "application->CreateSaveMockLibs(",
    "actionFtpTest": "raiseAndActivateWidget(curlFtpClientTestWidget)",
    "actionClDesc": "clDescWindow->setCentralWidget(clDesc)",
    "actionTcpServer": "tcpServerControlWindow->setCentralWidget(tcpServerControlWidget)",
    "actionVASimpleSettings": "videoAnalyticsSimpleWidget->show()",
}
RELOAD = "actionReloadParameters"
PATTERN = re.compile(r"(?:\b|on_)(" + "|".join(sorted(EXCLUDED | {"menuBroadcasters"})) + r")(?:\b|_)")
RENAME = {"actionStartChannel": "startSelectedChannelAction", "actionPauseChannel": "pauseSelectedChannelAction"}


def no_comments(text):
    # Keep quoted object names, discard commented-out connections.
    return re.sub(r"""(?:'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/""",
                  lambda m: " " if m[0].startswith("/") else m[0], text, flags=re.S)


def states(root):
    actions = root.findall(".//action")
    names = {node.get("name") for node in actions}
    if len(names) != len(actions):
        raise ValueError("duplicate action declaration")
    owners = {key: [] for key in names}
    for owner in root.findall(".//widget"):
        for ref in owner.findall("addaction"):
            if ref.get("name") in owners:
                owners[ref.get("name")].append(owner.get("name"))
    available = lambda node, key: node.findtext("./property[@name='%s']/bool" % key) != "false"
    return {node.get("name"): (owners[node.get("name")], available(node, "visible"),
                               available(node, "enabled")) for node in actions}


def check_xml(root):
    data = states(root)
    if len(data) != 70:
        raise ValueError("changed form")
    for name in sorted(EXCLUDED):
        owners, visible, enabled = data[name]
        expected = ([] if name in UNPLACED else ["menuWindow"] if name in WINDOW else
                    ["mainToolBar"] if name in TOOLBAR else ["menuBroadcasters"]
                    if name in BROADCASTERS else ["menuFile"])
        if (owners != expected or (name in WINDOW | TOOLBAR and visible)
                or (name in DISABLED and (enabled or not visible))):
            raise ValueError(name)
        action = root.find("./widget/action[@name='%s']" % name)
        if action is None or any(action.find("./property[@name='%s']" % key) is not None
                                 for key in ("shortcut", "shortcuts", "shortcutContext")):
            raise ValueError("shortcut or parent changed: " + name)
    for connection in root.findall(".//connection"):
        if PATTERN.search(" ".join(connection.itertext())):
            raise ValueError("XML connection")
    broadcasters = root.find(".//widget[@name='menuWindow']/widget[@name='menuBroadcasters']")
    if broadcasters is None or broadcasters.findtext("./property[@name='enabled']/bool") != "false":
        raise ValueError("menuBroadcasters")
    return data


def without_bindings(text):
    item = r"ui->(?:actionApplicationOptions|menuBroadcasters->menuAction\(\))"
    return re.sub(r'UContextHelp::assign\(\s*"[^"]+"\s*,\s*\{\s*' + item +
                  r'(?:\s*,\s*' + item + r')*\s*\}\s*\)\s*;', "", text)


def check_owner(source):
    text = no_comments(source)
    # A help-only assignment never creates a command. All other accesses are
    # limited to the known connections and their respective slot definitions.
    text = without_bindings(text)
    compact = re.sub(r"\s+", "", text)
    for name, effect in {**SLOTS, RELOAD: "application->ReloadParameters()"}.items():
        marker = "voidUGEngineControlWidget::" + name + "()"
        alt = "voidUGEngineControllWidget::" + name + "()"
        if name == "actionVASimpleSettings" and alt in compact:
            marker = alt
        body = compact.partition(marker)[2].split("voidUGEngineControl", 1)[0]
        if compact.count(marker) != 1 or effect not in body:
            raise ValueError("slot changed: " + name)
        compact = compact.replace(marker, "")
        if name in SLOTS:
            link = "connect(ui->%s,SIGNAL(triggered(bool)),this,SLOT(%s()));" % (name, name)
            if compact.count(link) != 1:
                raise ValueError("connection changed: " + name)
            compact = compact.replace(link, "")
    signal = "connect(ui->actionVASimpleSettings,SIGNAL(triggered(bool)),this,SIGNAL(showSimpleSettings()));"
    if compact.count(signal) != 1:
        raise ValueError("additional analytics signal")
    compact = compact.replace(signal, "")
    # Preserve the word boundary for on_action... auto-connections even after
    # whitespace removal. Quoted object names and ->action... are checked too.
    if PATTERN.search(compact):
        raise ValueError("unreviewed reference: " + PATTERN.search(compact)[1])
    if not re.search(r"#ifndef\s+RDK_DISABLE_EXT_GUI[^#]*ui->actionVASimpleSettings[^#]*#endif", text):
        raise ValueError("analytics guard changed")


def references():
    """Named references in handwritten production C++ only, not a call graph."""
    found = {}
    count = 0
    identifiers = [name.encode("ascii") for name in sorted(EXCLUDED | {"menuBroadcasters"})]
    for folder in ("App", "Libraries", "Rdk"):
        for path in sorted((ROOT / folder).rglob("*")):
            if path.suffix.lower() not in {".cpp",".h",".cxx",".cc",".hpp",".inl",".hxx"}:
                continue
            if path.name.startswith(("ui_", "moc_", "qrc_")):
                continue
            count += 1
            raw = path.read_bytes()
            if (b"action" not in raw and b"menuBroadcasters" not in raw) or not any(name in raw for name in identifiers):
                continue
            text = no_comments(raw.decode("utf-8", "replace"))
            if path == OWNER:
                text = without_bindings(text)
            names = sorted(set(PATTERN.findall(text)))
            if names:
                found[path.relative_to(ROOT).as_posix()] = names
    return count, found


class FormDeclarations(unittest.TestCase):
    def test_external_references(self):
        count, actual = references()
        relevant = sorted(SLOTS.keys() | {RELOAD})
        self.assertGreater(count, 0)
        self.assertEqual(actual, {"Rdk/GUI/Qt/UGEngineControlWidget.cpp": relevant,
                                  "Rdk/GUI/Qt/UGEngineControlWidget.h": relevant,
                                  "Rdk/GUI/Qt/UTableInfo.cpp": ["actionDeleteAll"]})

    def test_exact_exclusions(self):
        data = check_xml(ET.parse(FORM).getroot())
        topics = json.loads(TOPICS.read_bytes())
        self.assertEqual(len(EXCLUDED), 32)
        self.assertEqual(set(data) - topics.keys(), EXCLUDED)
        self.assertEqual(len(set(data) & topics.keys()), 38)
        channels = ET.parse(QT/"UCalculationChannelsWidget.ui").findall(".//action")
        toolbar = no_comments((QT/"UCalculationChannelsWidget.cpp").read_text("utf-8"))
        self.assertEqual(len(channels), 7)
        for node in channels:
            name = node.get("name")
            self.assertIn(RENAME.get(name, name), topics)
            self.assertIn("bar->addAction(ui->%s)" % name, toolbar)
            self.assertIn("listWidgetChannels->addAction(ui->%s)" % name, toolbar)
        self.assertEqual(len(topics), 45)

    def test_owner_and_dynamic_exception(self):
        cpp = OWNER.read_text("utf-8")
        check_owner(cpp)
        self.assertFalse(states(ET.parse(FORM).getroot())["actionCopyConfigFolderPath"][2])
        self.assertIn("ui->actionCopyConfigFolderPath->setEnabled(enabled)", cpp)
        self.assertIn("updateCopyConfigFolderPathAction();", cpp)
        self.assertIn("ui->actionCopyConfigFolderPath->setEnabled(false)", cpp)
        header = no_comments(OWNER.with_suffix(".h").read_text("utf-8"))
        header = re.sub(r"void\s+(?:" + "|".join(SLOTS.keys() | {RELOAD}) + r")\s*\(\s*\)\s*;", "", header)
        self.assertIsNone(PATTERN.search(header))

    def test_unavailable_routes(self):
        source = OWNER.read_text("utf-8")
        self.assertIn('UContextHelp::assign("designer.html#availability", {ui->actionApplicationOptions, ui->menuBroadcasters->menuAction()});', source)
        for language in ("ru", "en"):
            base = ROOT / "Bin/Help" / language
            section = (base/"designer.html").read_text("utf-8").split('name="availability"')[1].split("<h2>")[0]
            self.assertIn("Broadcasters", section)
            self.assertIn("Application Options", section)
            tcp = (base/"tcp-server-widget.html").read_text("utf-8")
            self.assertNotIn("Window → TcpServer", tcp)
            self.assertIn("TcpServer", tcp)
            links = (base/"component-links-widget.html").read_text("utf-8")
            self.assertGreaterEqual(links.count("View/Break link"), 2)
            self.assertNotIn('"View Links"', links)
            self.assertNotIn('"Просмотр связей"', links)


    def test_isolated_qt_form(self):
        evidence = json.loads((ROOT/"Docs/ResearchPortal/FormDeclarationEvidence.json").read_bytes())
        self.assertEqual(evidence["qt"], "5.15.2")
        self.assertEqual(evidence["namesChecked"], 70)
        self.assertEqual(evidence["states"], ["initial", "shown", "compact", "restored"])
        self.assertEqual(evidence["counts"]["category"], {"unplaced":15, "hidden":13, "disabled":4})
        self.assertEqual({row["name"] for row in evidence["rows"]}, EXCLUDED)
        self.assertEqual(len(evidence["rows"]), 32)
        for row in evidence["rows"]:
            expected = "unplaced" if row["name"] in UNPLACED else "disabled" if row["name"] in DISABLED else "hidden"
            self.assertEqual(row["category"], expected)
            self.assertFalse(row["reachable"])
            self.assertIn("UGEngineControllWidget.ui", row["evidence"])
        styles = evidence["styles"]
        self.assertEqual(set(styles), {"Windows","windowsvista","Fusion"})
        for name, style in styles.items():
            highlight = {"actionApplicationOptions", "menuBroadcasters"}
            self.assertEqual(set(style["disabledSelectedByArrow"]) & highlight,
                             highlight if name != "Fusion" else set())
            self.assertFalse(style["broadcastersEnabled"])
        for digest in [evidence["qtSha256"], evidence["formProbeSha256"], *evidence["sourceSha256"].values()]:
            self.assertRegex(digest, r"^[0-9a-f]{64}$")

    def test_build_flags(self):
        app = ROOT/"App/NeuroModeler"
        cmake = re.sub(r"#[^\n]*", "", (app/"CMakeLists.txt").read_text("utf-8"))
        self.assertRegex(cmake, r"target_compile_definitions\(\s*NeuroModeler\b[^)]*\bRDK_DISABLE_EXT_GUI\b")
        self.assertRegex((app/"NeuroModeler.pro").read_text("utf-8"), r"(?m)^\s*DEFINES\s*\+=\s*RDK_DISABLE_EXT_GUI\b")

    def test_other_real_objects(self):
        cpp = no_comments(OWNER.read_text("utf-8"))
        self.assertIn("new UTableInfo(this, application)", cpp)
        table = (QT/"UTableInfo.cpp").read_text("utf-8")
        self.assertIn("addAction(ui->actionDeleteAll)", table)
        self.assertIn("SLOT(slotDeleteAll())", table)
        self.assertIn("->DelAllComponents()", table)
        self.assertIn("Qt::ActionsContextMenu", (QT/"UTableInfo.ui").read_text("utf-8"))
        self.assertIn("execDialogUVisualControllWidget(componentLinks)", cpp)
        self.assertIn("viewLinksFromScheme(QString)", cpp)
        self.assertIn('"View/Break link"', (QT/"UModernDiagramContextMenu.cpp").read_text("utf-8"))
        tabs = ET.parse(FORM).findall(".//widget[@name='menuNew_Tab']/addaction")
        self.assertEqual([x.get("name") for x in tabs], ["actionWatches", "actionImages"])
        for tab in tabs:
            self.assertIn("on_%s_triggered" % tab.get("name"), cpp)

    def test_xml_negative_controls(self):
        for name, prop in [("actionTcpServer","visible"), ("actionApplicationOptions","enabled"),
                           ("menuBroadcasters","enabled")]:
            root = ET.parse(FORM).getroot()
            root.find(".//*[@name='%s']/property[@name='%s']/bool" % (name, prop)).text = "true"
            with self.assertRaises(ValueError, msg=name):
                check_xml(root)
        for kind in ("shortcut", "placement", "connection"):
            root = ET.parse(FORM).getroot()
            if kind == "shortcut":
                ET.SubElement(root.find(".//action[@name='actionFtpTest']"), "property", name="shortcut")
            elif kind == "placement":
                ET.SubElement(root.find(".//widget[@name='menuWindow']"), "addaction", name="actionCreateSaveMockLibs")
            else:
                ET.SubElement(ET.SubElement(root, "connection"), "sender").text = RELOAD
            with self.assertRaises(ValueError, msg=kind):
                check_xml(root)

    def test_cpp_negative_controls(self):
        cpp = OWNER.read_text("utf-8")
        for extra in ("ui->actionTcpServer->setVisible(true);",
                      "auto *x = ui->actionClassesDescriptio;",
                      'w->findChild<QAction*>("actionFtpTest");',
                      "void X::on_actionReloadParameters_triggered(){}",
                      "ui->menuBroadcasters->menuAction()->setEnabled(true);"):
            with self.assertRaises(ValueError, msg=extra):
                check_owner(cpp + "\n" + extra)
        with self.assertRaises(ValueError):
            check_owner(cpp.replace("SLOT(actionClDesc())", "SLOT(otherSlot())"))


if __name__ == "__main__":
    unittest.main()

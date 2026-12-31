"""Static routes and behavior for Test Creator, link editors and class descriptions."""
from collections import Counter
from pathlib import Path
import re
import sys
import unittest
from xml.etree import ElementTree as ET

BASE = Path(__file__).resolve().parents[2]
ROOT = BASE
if __name__ == "__main__" and "--root" in sys.argv:
    i = sys.argv.index("--root")
    ROOT = Path(sys.argv[i + 1]).resolve()
    del sys.argv[i:i + 2]
    sys.path.insert(0, str(ROOT/"Scripts/ResearchPortal"))

from guide_bundle import Body
from gui_commands import LEX
from inventory import check_content, require

QT = Path("Rdk/GUI/Qt")
TEST, LINKS, QUICK, CLASS, FAV = (
    "UCreateTestWidget", "UComponentLinksWidget", "UQuickLinkDialog",
    "UClassDescriptionDisplay", "UClassFavoritesEditor")
PAGES = {TEST:"test-creator", LINKS:"component-links-widget", QUICK:"component-links-widget",
         CLASS:"class-editor", FAV:"class-editor"}
# Dynamic identifiers and ui fields are distinguished by a leading @.
BINDINGS = {
    TEST: {
        "duration":"lineEditPeriodSize radioButtonSteps radioButtonMilliseconds",
        "delta":"lineEditDelta", "add":"pushButtonAddProperty treeWidgetSelectedProperties",
        "remove":"pushButtonDeleteSelectedProperty pushButtonClearTest",
        "save":"pushButtonCreateTest pushButtonCancel"},
    LINKS: {
        "break":"treeWidgetLinks pushButtonBreakLink", "nested":"hideInternalLinksCheckBox",
        "close":"autoCloseDisableCheckBox pushButtonCancel",
        "switch":"treeWidgetOutputs treeWidgetInputs pushButtonCreateLink",
        "ports":"treeWidgetOutputs treeWidgetInputs", "create":"pushButtonCreateLink"},
    QUICK: {
        "quick":"@m_outputFilter @m_inputFilter @m_outputTree @m_inputTree",
        "preview":"@m_createButton @m_cancelButton @m_preview"},
    CLASS: {
        "class":"textEditHeader textEditDescription",
        "properties":"listWidgetProperties textEditHeaderProp textEditDescProp",
        "selection":"spinBoxDataSelecType lineEditValList lineEditStep",
        "favorites":"treeWidgetFavorites @createNewFavorite @deleteFavorite",
        "save":"pushButtonCancel"},
    FAV: {
        "path":"@this @componentList lineEditFullPath lineEditFavName",
        "insert":"pushButtonCreate pushButtonClose"}}


def read(path):
    overlay = BASE/path
    return (overlay if overlay.is_file() else ROOT/path).read_text(encoding="utf-8-sig")


def code(path):
    return "".join(m[0] for m in LEX.finditer(read(path)) if not m[0].startswith(("//", "/*")))


def group(form, anchor):
    ids = [n[1:] if n.startswith("@") else "ui->"+n for n in BINDINGS[form][anchor].split()]
    return f'UContextHelp::assign("{PAGES[form]}.html#{anchor}",' + "{" + ",".join(ids) + "});"


def check_form(form, src):
    expected = [group(form, anchor) for anchor in BINDINGS[form]]
    actual = re.findall(r'UContextHelp::assign\("[^"]+",\{[^}]+\}\);', src)
    require(Counter(actual)==Counter(expected), "wrong or missing help route "+form)
    if form!=QUICK:
        ui = ET.fromstring(read(QT/(form+".ui")))
        interactive = {w.get("name") for w in ui.iter("widget")
                       if w.get("class") in {"QTreeWidget","QListWidget","QPushButton","QCheckBox",
                                              "QRadioButton","QLineEdit","QSpinBox","QTextEdit"}}
        bound = {n for names in BINDINGS[form].values() for n in names.split() if not n.startswith("@")}
        require(interactive==bound and not ui.findall(".//action"), "changed form inventory "+form)
        require(src.index("ui->setupUi(this);") < src.index(expected[0]), "form not ready")
    for anchor, names in BINDINGS[form].items():
        for name in names.split():
            if name.startswith("@") and name!="@this":
                require(name[1:]+"=new" in src[:src.index(group(form, anchor))], "object not ready "+name)
    if form==LINKS:
        # This widget is reused across all three modes. Both assignments are necessary.
        require("::AUpdateInterface(){if(mode==3){"+group(LINKS,"switch")+"}else{"+
                group(LINKS,"ports")+group(LINKS,"create")+"}switch(mode)" in src, "stale switch route")
    elif form==CLASS:
        require("clFavEditor=newUClassFavoritesEditor(ClassName);clFavEditor->setParent(this,Qt::Window);"
                in src, "favorites outside F1 scope")
        for action in ("createNewFavorite", "deleteFavorite"):
            require("ui->treeWidgetFavorites->addAction("+action+");" in src and
                    "connect("+action+",SIGNAL(triggered()),this,SLOT("+action+
                    ("EditorSlot" if action=="createNewFavorite" else "Slot")+"()));" in src, action)


class OtherToolsHelp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = {f:code(QT/(f+".cpp")) for f in BINDINGS}

    def contains(self, source, *fragments):
        for fragment in fragments:
            self.assertTrue(fragment in source, fragment)

    def test_controls(self):
        for form, src in self.src.items():
            check_form(form, src)
        shell = code(QT/"UGEngineControlWidget.cpp")
        self.contains(shell, 'UContextHelp::assign("test-creator.html",{ui->actionTestCreator,createTestWidget});',
                      'UContextHelp::assign("component-links-widget.html",{componentLinks});',
                      '::actionTestCreator(){execDialogUVisualControllWidget(createTestWidget);}',
                      'componentLinks->initWidget(firstComponentName,secondComponentName,3);')
        ui = ET.fromstring(read(QT/"UGEngineControllWidget.ui"))
        self.assertIsNotNone(ui.find(".//widget[@name='menuWindow']/addaction[@name='actionTestCreator']"))
        self.assertEqual(ui.findtext(".//action[@name='actionClDesc']/property[@name='visible']/bool"), "false")
        self.contains(code(QT/"UModernDiagramContextMenu.cpp"),
                      'UContextHelp::assign("modern-diagram.html#class",{actionClassDescription,m_actionComponentGui});',
                      'dialog.setProperty("helpTopic","modern-diagram.html#quick");',
                      'classDescWindow->setCentralWidget(display);')
        self.contains(code(QT/"UContextHelp.h"), 'if(auto*parent=widget->parentWidget())returnparent;',
                      'action->property("helpTopic").toString()', 'if(w==root)')
        for form, source in self.src.items():
            self.assertNotIn("installEventFilter(this)", source, form)

    def test_test_case(self):
        src = self.src[TEST]
        self.contains(src, "GetModelLock(Core_GetSelectedChannelIndex())",
                      "item->setText(4,ui->lineEditDelta->text());", 'storage.Create("TestCase");',
                      'storage.AddNode("CalculateDuration");', 'storage.SetNodeAttribute("Steps",',
                      'storage.SetNodeAttribute("Milliseconds",', 'storage.AddNode("ConfigFilePath");',
                      "QDir::current().relativeFilePath(", "storage.SaveToFile(fileName.toLocal8Bit().constData());",
                      'connect(ui->pushButtonClearTest,SIGNAL(pressed()),ui->treeWidgetSelectedProperties,SLOT(clear()));')
        self.assertNotRegex(src, r"\b(?:ProcessTest|ProcessTests|StartChannel|StepChannel)\(")
        runner = code(Path("Rdk/Core/Application/UTestManager.cpp"))
        self.contains(runner, 'testsXML.LoadFromFile(file_name,"UTestCases")', 'testsXML.SelectNode("UTest",i)',
                      "Application->StepChannel(-1);", "Application->StartChannel(-1);Sleep(calcDuration);Application->PauseChannel(-1);",
                      "fabs(value-doubleStr))<=doubleDelta;", "returnstatic_cast<size_t>(value.GetSize())==strs.size();")

    def test_links(self):
        src = self.src[LINKS]
        self.contains(src, 'ui->pushButtonCreateLink->setText("Switch");',
                      'ui->groupBox_2->setTitle("Outputs 2");', "ui->groupBox_3->setVisible(false);",
                      "ui->hideInternalLinksCheckBox->isChecked()", "Model_CreateLinkByName(", "Model_BreakLinkByName(",
                      "Model_SwitchOutputLinks(", "ui->autoCloseDisableCheckBox->checkState()")
        net = code(Path("Rdk/Core/Engine/UNet.cpp"))
        self.assertLess(net.index("pitem1->DisconnectAll(item1.Name);"),
                        net.index("pitem2->Connect(conns[i],item2.Name,conn_names[i]"))
        self.contains(self.src[QUICK], "input->CompareElemLanguageType(*output)", "item->isSelected()",
                      "item->parent()->isExpanded()", "m_createButton->setEnabled(ready);",
                      "if(m_createButton->isEnabled())QDialog::accept();")

    def test_description(self):
        self.contains(self.src[CLASS], 'text().split(" ")', 'ClassDescription->SetPropertyDescription(',
                      '::hideEvent(QHideEvent*event){if(clFavEditor!=NULL){clFavEditor->hide();}SaveDescription();}',
                      "storage->SaveClassDescriptionToFile(ClassName);", "ClassDescription->AddNewFavorite(")
        self.contains(code(Path("Rdk/Core/Engine/UContainerDescription.cpp")), 'Favorites[name]=path;')
        self.contains(self.src[FAV], 'connect(componentList,&USingleClassListWidget::parameterChanged,ui->lineEditFullPath,',
                      "ui->lineEditFullPath->text().isEmpty()||ui->lineEditFavName->text().isEmpty()",
                      "emitCreateNewFavorite(")

    def test_pages(self):
        both = []
        for lang in ("ru","en"):
            root = Path("Bin/Help")/lang
            anchors = {}
            for page in set(PAGES.values()):
                filename = page+".html"
                text = read(root/filename)
                check_content(text)
                parsed = Body(filename,text)
                anchors[page] = re.findall(r'<a name="([^"]+)"></a>', text)
                self.assertEqual(len(set(anchors[page])),len(anchors[page]))
                for target, anchor in parsed.links:
                    target_text = read(root/(target+".html"))
                    if anchor:
                        self.assertIn('<a name="'+anchor+'"></a>',target_text)
                if page==PAGES[TEST]:
                    self.contains(text,"Test Creator","Add Property","Milliseconds","Steps","0.125",
                                  "ConfigFilePath","UTestCases","MDMatrix","SUCCESS","WEIRD")
                elif page==PAGES[LINKS]:
                    self.assertGreaterEqual(text.count("View/Break link"),2)
                    self.contains(text,"Outputs 1","Outputs 2","Disable auto close","Quick Link...","Shift")
                else:
                    self.contains(text,"Class Description","Value List","Favorite Name","Yes","No")
            for form in BINDINGS:
                self.assertTrue(BINDINGS[form].keys() <= set(anchors[PAGES[form]]))
            both.append(anchors)
        self.assertEqual(*both)

    def test_negative_controls(self):
        for form, before, after in [
                (TEST, "test-creator.html#delta", "test-creator.html#save"),
                (LINKS, "if(mode==3)", "if(mode==1)"),
                (CLASS, "clFavEditor->setParent(this,Qt::Window);", ""),
                (QUICK, "m_inputTree=newQTreeWidget();", "")]:
            modified = self.src[form].replace(before,after,1)
            self.assertNotEqual(modified,self.src[form])
            with self.assertRaises(ValueError):
                check_form(form, modified)


if __name__ == "__main__":
    unittest.main()

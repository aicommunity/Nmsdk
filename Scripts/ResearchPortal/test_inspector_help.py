"""Static audit of the property inspector and the two component-list forms."""
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sys
import unittest
from xml.etree import ElementTree as ET

from guide_bundle import Body, ROOT
from help_commands import scrub
from inventory import check_content, require, unique

QT = Path("Rdk/GUI/Qt")
EDITOR = "UComponentPropertyChanger"
LEGACY = "UComponentsListWidget"
MODERN = LEGACY+"Modern"
FORMS = (EDITOR, LEGACY, MODERN)
PROPERTIES = "component-property-editor.html"
COMPONENTS = "components-list-widget.html"
# UI id -> topic anchor and actual slot. The two Qt auto-connected slots
# deliberately have no explicit connect in either list constructor.
TOOLS = {
    "actionSetGlobal": ("global", "actionSetGlobal"),
    "actionSetGlobalOwner": ("global", "actionSetGlobalOwner"),
    "actionReload": ("reload", "reloadPropertys"),
    "actionShowXML": ("xml", "actionShowXML"),
}
LIST = {
    "actionComponentMoveUp": ("move", "componentMoveUp"),
    "actionComponentMoveDown": ("move", "componentMoveDown"),
    "actionComponentRename": ("rename", "componentRename"),
    "actionComponentDelete": ("delete", "componentDelete"),
    "actionComponentReset": ("state", "componentReset"),
    "actionComponentCalculate": ("state", "componentCalculate"),
    "actionComponentInit": ("state", "componentInit"),
    "actionComponentUnInit": ("state", "componentUnInit"),
    "actionDefaultAllParameters": ("defaults", "on_actionDefaultAllParameters_triggered"),
    "actionCopyNameToClipboard": ("copy", "componentCopyNameToClipboard"),
    "actionCopyLongNameToClipboard": ("copy", "componentCopyLongNameToClipboard"),
    "actionCopyClassNameToClipboard": ("copy", "componentCopyClassNameToClipboard"),
    "actionComponentGUI": ("gui", "componentGUI"),
    "actionReloadTree": ("tree", "on_actionReloadTree_triggered"),
    "actionCopyPropertyNameToClipboard": ("clipboard", "propertyCopyNameToClipboard"),
    "actionCopyPropertyValueToClipboard": ("clipboard", "propertyCopyValueToClipboard"),
    "actionPastePropertyValueFromClipboard": ("clipboard", "propertyPasteValueFromClipboard"),
}
UNUSED = {"action"+op+p for op in ("DefaultAll","Reload","SetGlobal","SetGlobalOwner","Show")
          for p in ("Parameters","Inputs","Outputs","State")
          if (op,p)!=("DefaultAll","Parameters")}
UNUSED = {s+"XML" if s.startswith("actionShow") else s for s in UNUSED}
DYNAMIC = {
    "toggleModeButton": ("tree","toggleTreeViewMode","☰"),
    "ctrlEnter": ("multiline","accept","Ctrl+Return"),
    "m_actionEditProperty": ("edit","propertyEditValue","Edit value…"),
    "m_actionShowPropertyXml": ("xml","propertyShowXml","Show XML…"),
    "m_actionFavoritesShowInAllSections": ("favorites","onFavoritesShowInAllSectionsToggled",
                                           "Show in all matching sections"),
}
LIST_SECTIONS = {"tree","move","rename","delete","copy","state","defaults","gui"}


def read(path):
    # Also supports an isolated overlay mirroring these relative paths.
    overlay = Path(__file__).resolve().parents[2]/path
    return (overlay if overlay.is_file() else ROOT/path).read_text(encoding="utf-8-sig")


def code(text):
    return "".join(m[0] for m in scrub(text))


def demand(text, *tokens):
    for token in tokens:
        require(token in text, "missing source evidence "+token)


def address(anchor):
    return (COMPONENTS if anchor in LIST_SECTIONS else PROPERTIES)+"#"+anchor


def audit(owner, raw, xml):
    text = code(raw)
    ui = ET.fromstring(xml)
    fields = {a.get("name"):a for a in ui.findall(".//action")}
    spec = TOOLS if owner == EDITOR else LIST
    require(len(fields)==len(ui.findall(".//action")) and
            set(fields)==spec.keys() | (set() if owner==EDITOR else UNUSED), owner+" action inventory")
    require(not ui.findall(".//addaction") and not ui.findall(".//connection"), owner+" new placement")
    placed = re.findall(r"addAction\(ui->(\w+)\)",text)
    require(set(placed)==spec.keys(), owner+" menu membership")
    topics = {}
    for topic, ids in re.findall(r'UContextHelp::assign\("([^"]+)",\{([^}]+)\}\);', text):
        for receiver in ids.split(","):
            if receiver=="&dialog" and owner==EDITOR:
                continue  # these are two separate local selection dialogs
            require(receiver not in topics, "duplicate receiver "+receiver)
            topics[receiver] = topic
    rows = []
    for key,node in fields.items():
        caption = node.findtext("property[@name='text']/string")
        if key not in spec:
            require("ui->"+key not in text and "on_"+key+"_" not in text and
                    node.find("property[@name='shortcut']") is None,key)
            rows.append(dict(owner=owner,key=key,caption=caption,status="unplaced",topic="",target=""))
            continue
        anchor, slot = spec[key]
        require(topics.get("ui->"+key)==address(anchor), owner+" "+key)
        require(all(node.findtext("property[@name='%s']/bool"%p)!="false" for p in ("enabled","visible")),
                "unexpected flag "+key)
        if slot.startswith("on_"):
            demand(text, "void"+owner+"::"+slot+"()", "ui->setupUi(this);")
            demand(code(read(QT/(owner+".h"))), "void"+slot+"();")
        else:
            target = "componentsList" if key=="actionReload" else "this"
            demand(text,f"connect(ui->{key},SIGNAL(triggered()),{target},SLOT({slot}()));")
        if owner == EDITOR:
            demand(text,"ui->toolBarControll->addAction(ui->"+key+");")
        elif anchor!="clipboard":
            demand(text,"componentsTree->addAction(ui->"+key+");")
        elif owner==LEGACY:
            for tab in ("Parameters","State","Inputs","Outputs"):
                demand(text,f"ui->treeWidget{tab}->addAction(ui->{key});")
        else:
            demand(text,"tree->addAction(ui->"+key+");")
        disabled = key=="actionComponentGUI"
        flags = re.findall("ui->"+key+r"->set(?:Enabled|Visible)\(([^)]+)\)",text)
        require(flags==(["false"] if disabled else []),"changed runtime flag "+key)
        rows.append(dict(owner=owner,key=key,caption=caption,status="disabled" if disabled else "mapped",
                         topic=address(anchor),target=slot))
    objects = re.findall(r"(\w+)=new(?:QAction|QShortcut|QToolButton|QPushButton)\(",text)
    objects = [obj for obj in objects if obj+"->setSeparator(true);" not in text]
    expected = {"reference"} if owner==EDITOR else set(DYNAMIC) if owner==MODERN else set()
    require(Counter(objects)==Counter(expected), owner+" dynamic command set")
    if owner==EDITOR:
        require(topics.get("this")==PROPERTIES and topics.get("propertyXML")==address("xml"),"editor fallback")
        require(text.count('UComponentPropertySelectionWidgetdialog(this,3,application);'
                           'UContextHelp::assign("component-property-editor.html#global",{&dialog});')==2,
                "global selection dialogs")
        demand(text,'reference->setObjectName("componentGuideButton")',
               'connect(reference,&QToolButton::clicked,this,[context,reference]{context->fieldHelp(reference);});',
               'if(target!=reference&&(!tree||!inside||!tree->currentItem()||!tree->currentItem()->isSelected()))returnfalse;',
               'constbooltypeOnly=qobject_cast<UComponentListTreeWidgetModern*>(tree)!=nullptr;',
               'constautofield=typeOnly?QString():componentsList->getSelectedPropertyName();',
               'view->selectEntry(id.first,id.second,field);',
               'if(line&&componentsList->isAncestorOf(line)){QToolTip::showText(',
               'view->fieldPreview()', 'returntrue;}view->show();view->raise();view->activateWindow();')
        require(text.index("view->selectEntry(")<text.index("view->fieldPreview()")<text.index("view->show();"),
                "editing must keep the focus")
        rows.append(dict(owner=owner,key="componentGuideButton",caption="F1",status="reference",
                         topic="",target="UComponentGuide::selectEntry"))
    else:
        demand(code(read(QT/(owner+".h"))), "setContextMenuPolicy(Qt::ActionsContextMenu);",
               "emitmoveComponentUp();", "emitmoveComponentDown();")
        demand(text, "SIGNAL(moveComponentUp()),this,SLOT(componentMoveUp())",
               "SIGNAL(moveComponentDown()),this,SLOT(componentMoveDown())")
    if owner==MODERN:
        for obj,(anchor,slot,caption) in DYNAMIC.items():
            require(topics.get(obj)==address(anchor),obj)
            demand(text,'"'+caption+'"')
            if obj=="ctrlEnter":
                demand(text, 'connect(ctrlEnter,&QShortcut::activated,&dialog,&QDialog::accept);')
            else:
                role = ("QToolButton::clicked" if obj=="toggleModeButton" else
                        "QAction::toggled" if obj=="m_actionFavoritesShowInAllSections" else "QAction::triggered")
                demand(text,f"connect({obj},&{role},this,&{owner}::{slot});")
            rows.append(dict(owner=owner,key=obj,caption=caption,status="mapped",topic=address(anchor),target=slot))
        require(topics.get("m_propertyXmlDialog")==address("xml") and
                topics.get("&dialog")==address("multiline"), "dialogs")
        demand(text, "m_actionEditProperty->setShortcut(QKeySequence(Qt::Key_F2));",
               "ui->horizontalLayoutTreeWidget->insertWidget(1,toggleModeButton);",
               "ui->treeWidgetFavorites->addAction(m_actionFavoritesShowInAllSections);",
               "for(QTreeWidget*tree:{ui->treeWidgetParameters,ui->treeWidgetState,ui->treeWidgetInputs,"
               "ui->treeWidgetOutputs,ui->treeWidgetFavorites}){tree->addAction(m_actionEditProperty);"
               "tree->addAction(m_actionShowPropertyXml);",
               "m_unifiedTree->addAction(m_actionEditProperty);","m_unifiedTree->addAction(m_actionShowPropertyXml);")
    return rows


def pages(rows):
    for locale in ("ru", "en"):
        folder = Path("Bin/Help")/locale
        chapters = {}
        for filename, count in ((COMPONENTS,14),(PROPERTIES,11)):
            raw = read(folder/filename)
            check_content(raw)
            body = Body(filename,raw)
            require(len(body.page.entries)==count, "headings "+filename)
            for page, target in body.links:
                linked = read(folder/(page+".html"))
                require(not target or linked.count('<a name="'+target+'">')==1, page+" missing "+str(target))
            for anchor, content in re.findall(r'<a name="([\w-]+)"></a>(.*?)(?=<h[123]>|</body>)',raw,re.S):
                key = filename+"#"+anchor
                require(key not in chapters,"duplicate "+key)
                chapters[key] = re.sub("<[^>]+>","",content)
        require(len(chapters)==15,"inspector anchors "+locale)
        for row in rows:
            if row["topic"]:
                require(row["caption"] in chapters[row["topic"]],locale+" caption for "+row["key"])
        demand(chapters[address("edit")],"F2","Enter")
        demand(chapters[address("delete")],"Shift")
        demand(chapters[address("defaults")],"Shift")
        demand(chapters[address("xml")],"Default All","Reload","Close")


def routing(context):
    text = code(context)
    demand(text, "constauto*action=menu?menu->activeAction():bar?bar->activeAction():button?button->defaultAction():nullptr;",
           'topic=action->property("helpTopic").toString();',
           "if(!menu&&!bar&&fieldHelp&&fieldHelp(target))returntrue;",
           'if(w->property("helpScope").toBool())returnfalse;',
           "if(scope)scope->open(topic,QApplication::activeModalWidget());")
    require(text.index("fieldHelp(target)") < text.index("scope->open(topic"),"late field help")


def collect():
    routing(read(QT/"UContextHelp.h"))
    demand(code(read(QT/"UComponentGuide.h")), "voidselectEntry(constQString&library,constQString&type,constQString&property)",
           "QStringfieldPreview()const", "preview.clear();if(entries.isEmpty())return;")
    demand(code(read(QT/"UGEngineControlWidget.cpp")),
           'UContextHelp::assign("component-property-editor.html",{ui->actionComponentsControl,propertyChanger,ui->dockWidgetComponentsList});')
    rows = []
    for form in FORMS:
        rows.extend(audit(form,read(QT/(form+".cpp")),read(QT/(form+".ui"))))
    unique(((r["owner"],r["key"]) for r in rows),"form and action")
    require(Counter(r["status"] for r in rows)==dict(mapped=41,reference=1,disabled=2,unplaced=38),"scope drift")
    pages(rows)
    return rows


class InspectorHelp(unittest.TestCase):
    def test_inventory(self):
        rows = collect()
        self.assertEqual(len(rows),82)
        self.assertEqual(Counter(r["owner"] for r in rows if r["status"] in {"mapped","reference"}),
                         {EDITOR:5,LEGACY:16,MODERN:21})

    def test_swaps_and_missing_commands(self):
        for owner,old,new in (
            (EDITOR,"#global","#edit"),
            (EDITOR,'{ui->actionShowXML}', '{ui->actionReload}'),
            (EDITOR,'!tree->currentItem()->isSelected()', 'false'),
            (EDITOR,'{this}', '{reference}'),
            (EDITOR,'view->fieldPreview()', 'view->windowTitle()'),
            (LEGACY,"#delete","#rename"),
            (LEGACY,"ui->actionComponentGUI->setEnabled(false)","ui->actionComponentGUI->setEnabled(true)"),
            (LEGACY,"SLOT(componentMoveDown())","SLOT(componentMoveUp())"),
            (MODERN,"Qt::Key_F2","Qt::Key_F3"),
            (MODERN,'#favorites','#global'),
            (MODERN,"QShortcut::activated","QShortcut::activatedAmbiguously"),
            (MODERN,"tree->addAction(m_actionShowPropertyXml);",""),
            (MODERN,'m_unifiedTree->addAction(m_actionEditProperty);',''),
        ):
            with self.subTest(owner=owner,old=old):
                raw = read(QT/(owner+".cpp"))
                self.assertIn(old, raw)
                with self.assertRaises((ValueError, KeyError)):
                    audit(owner,raw.replace(old,new),read(QT/(owner+".ui")))

    def test_menu_precedence(self):
        context = read(QT/"UContextHelp.h")
        with self.assertRaises(ValueError):
            routing(context.replace("!menu && !bar && fieldHelp","fieldHelp"))

    def test_model_contract(self):
        engine = Path("Rdk/Core/Engine")
        net = code(read(engine/"UNet.cpp"))
        demand(net, "if(GetClass()==classid)", "GetOwner()->GetClass()==owner_classid",
               "SetGlobalComponentPropertyValue(classid,paramname,buffer);",
               "SetGlobalOwnerComponentPropertyValue(classid,owner_classid,paramname,buffer);")
        demand(code(read(QT/"UPropertyXMLWidget.cpp")),
               "Env_Default(componentName.toLocal8Bit(),false);","Model_SetComponentProperties(")
        for owner in (LEGACY,MODERN):
            text = code(read(QT/(owner+".cpp")))
            self.assertGreaterEqual(text.count("QApplication::keyboardModifiers()!=Qt::ShiftModifier"),2)
            demand(text,"MModel_DelComponent(","storage->DefaultObject(object);","MModel_ChangeComponentPosition(")
        demand(code(read(QT/(MODERN+".cpp"))),"if(m_favoritesShowInAllSections)",
               "m_favoritesShowInAllSections=checked;", "applyPropertyValueFromEditor(item,value);",
               "if(item->data(1,Qt::CheckStateRole).isValid())returnfalse;")


def export(folder):
    rows = collect()
    folder.mkdir(parents=True,exist_ok=False)
    (folder/"inspector.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    with (folder/"inspector.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(Counter(r["status"] for r in rows))


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--out":
        export(Path(sys.argv[2]))
    else:
        unittest.main()

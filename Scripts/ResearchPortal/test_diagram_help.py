"""Cross-check live action receivers and the bilingual scheme manual."""
from collections import Counter
import json
from pathlib import Path
import re
import unittest

import gui_commands as g
from guide_bundle import Body, ROOT
from inventory import check_content, json_object, require

HEADINGS = "nodes search view palette ports links create quick switch move edit class copy state cache".split()
DIAGRAM = "modern-diagram.html"
DESCRIPTION = "designer.html#description"
EXTRA = {
    "UModernDiagramContainerWidget": {"m_floatDialog": "palette", "m_pinnedHost": "palette", "classesList": "palette"},
    "UModernDiagramNodeItem": {"m_portListWidget":"ports"},
    "UModernDiagramWidget": {"m_nodeSearchEdit":"search", "m_mainView":"view", "this":"view"},
    "UProjectDescriptionWindow": {obj:"description" for obj in ["this","m_toolBar","m_markdownViewer","m_markdownEditor"]},
}


def bindings(path, text, topics):
    stm = Path(path).stem
    flat = "".join(m[0] for m in g.LEX.finditer(text) if not m[0].startswith(("//","/*")))
    groups = {}
    seen = []
    captions = {}
    for address, names in re.findall(r'UContextHelp::assign\("([^"]+)",\{([^}]+)\}\);',flat):
        for name in names.split(","):
            require(name not in groups, "duplicate "+name)
            groups[name] = address
    for row in g.cpp_entries(path, text, Counter()):
        key = stm+"::"+("key/"+row["shortcut"] if row["kind"]=="shortcut" else row["variable"])
        obj = row.get("variable")
        require(obj in groups and groups[obj] == topics[key], f"{path}:{row['line']} {obj} binding")
        seen.append(key)
        address = groups.pop(obj)
        if stm == "UModernDiagramContextMenu":
            require("m_contextMenu->addAction("+obj+");" in flat, key+" missing menu item")
            caption = re.search(obj+r'->setText\("([^"]+)"\);', flat)
            require(caption, key+" missing caption")
            captions[caption[1]] = address.split("#")[1]
    expected = {obj:(DESCRIPTION if anchor=="description" else DIAGRAM+"#"+anchor)
                for obj,anchor in EXTRA.get(stm,{}).items()}
    require(groups == expected, stm+" focus destinations changed")
    terms = {
        "UModernDiagramNodeItem": ["m_owner->m_scene->addWidget(m_portListWidget)",
                                   "m_portListWidgetProxy->setFocus();m_portListWidget->setFocus();"],
        "UModernDiagramWidget": ['m_mainView->setProperty("helpProxyHost",true);', 'm_miniMap->setInteractive(false);'],
        "UModernDiagramContextMenu": ['dialog.setProperty("helpTopic","modern-diagram.html#quick");',
                                      'dialog.setProperty("helpTopic","modern-diagram.html#edit");',
                                      'classDescWindow->setProperty("helpTopic","modern-diagram.html#class");'],
        "UModernDiagramContainerWidget": ["m_floatDialog=newQDialog(this,", "setupClassesHosts();"],
    }
    for term in terms.get(stm,[]):
        require(term in flat, stm+" missing "+term)
    if stm=="UProjectDescriptionWindow":
        before, tail = text.split('m_backButton = new QPushButton',1)
        require('#ifdef RDK_USE_QT_WEBENGINE' in before.split('m_toolBar->addWidget(m_saveButton);',1)[1]
                and 'm_backButton, m_forwardButton, m_homeButton' in tail.split("#endif",1)[0],
                "conditional navigation controls misplaced")
    return seen,captions


def help_page(text, captions):
    check_content(text)
    page = Body(DIAGRAM,text)
    require([e["anchor"] for e in page.page.entries[1:]] == HEADINGS,"changed heading order")
    pieces = re.split(r'<h2><a name="([a-z]+)"></a>', text)
    bodies = dict(zip(pieces[1::2],pieces[2::2]))
    for caption,anchor in captions.items():
        require("<b>"+caption+"</b>" in bodies[anchor], "caption "+caption+" missing from "+anchor)
    for name, anchor in {"Ctrl+F":"search","Ctrl+0":"view","Reset zoom":"view","Component classes":"palette",
                         "Pin":"palette","Unpin":"palette","Enter":"ports","Esc":"ports"}.items():
        require(name in bodies[anchor], anchor+" missing "+name)
    require(("designer","description") in page.links,"missing project description link")
    return page.links


class DiagramHelp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.topics = json.loads((ROOT/"Tests/Integration/GUI/DiagramHelpTopics.json").read_bytes(),
                                object_pairs_hook=json_object)
        cls.inputs = {name:(ROOT/("Rdk/GUI/Qt/"+name+".cpp")).read_text(encoding="utf-8-sig")
                      for name in {key.split("::")[0] for key in cls.topics}}

    def test_receivers(self):
        actual = []
        for name,text in self.inputs.items():
            keys,_ = bindings("Rdk/GUI/Qt/"+name+".cpp", text, self.topics)
            actual.extend(keys)
        self.assertEqual(len(actual), 38)
        self.assertCountEqual(actual, self.topics.keys())
        self.assertEqual(list(self.topics.values()).count(DESCRIPTION), 6)
        body = (ROOT/"Rdk/GUI/Qt/UContextHelp.h").read_text(encoding="utf-8-sig")
        for token in ('proxy->scene()->views()', 'view->property("helpProxyHost")', 'view->scene()->focusItem()',
                      'proxy->widget()->property("helpTopic")','w=helpParent(w)','topic=focusedTopic(w)'):
            self.assertIn(token,body)

    def test_captions(self):
        name = "UModernDiagramContextMenu"
        _,labels = bindings("Rdk/GUI/Qt/"+name+".cpp", self.inputs[name], self.topics)
        self.assertEqual(len(labels),24)
        for lang in ("ru", "en"):
            folder = ROOT/"Bin/Help"/lang
            text = (folder/DIAGRAM).read_text(encoding="utf-8-sig")
            for filename, anchor in help_page(text,labels):
                source = (folder/(filename+".html")).read_text(encoding="utf-8-sig")
                self.assertTrue(not anchor or f'name="{anchor}"' in source, (lang,filename,anchor))
            description = (folder/"designer.html").read_text(encoding="utf-8-sig").split('name="description"')[1].split('<h2>')[0]
            for label in ("Edit","View","Save","Back","Forward","Home"):
                self.assertIn("<b>"+label+"</b>", description)
            with self.assertRaises(ValueError):
                help_page(text.replace("<b>Finish switching</b>","<b>Finish link</b>"),labels)

    def test_swapped_topics(self):
        for key,address in self.topics.items():
            wrong = "modern-diagram.html#ports" if address.endswith("#view") else "modern-diagram.html#view"
            name = key.split("::")[0]
            with self.subTest(key=key), self.assertRaises(ValueError):
                bindings("Rdk/GUI/Qt/"+name+".cpp", self.inputs[name], {**self.topics,key:wrong})

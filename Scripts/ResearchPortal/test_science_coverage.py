"""Static edition acceptance tests. No web server or simulation is required."""
import json
import unittest

import science_coverage as c


class Coverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = c.ui_files(c.ROOT)
        cls.report = c.audit(c.ROOT,cls.files)

    def test_denominators(self):
        base,science = self.report["baseline"],self.report["science"]
        self.assertEqual((base["registered"], base["withCatalog"], base["noCatalog"]), (42,12,30))
        self.assertEqual((base["internalQuestions"],base["internalFiles"]),(34,84))
        self.assertEqual((base["excludedProjects"],base["excludedClasses"]),(92,2))
        self.assertEqual((science["catalogTasks"],science["scienceTasks"]), (41,49))
        self.assertEqual(science["practice"],c.PRACTICE)
        self.assertEqual((science["topicCount"],science["distinctVariants"],science["distinctProjects"]),(31,301,299))
        self.assertEqual((science["registeredPaths"],science["supplementalPaths"]),(221,191))
        self.assertEqual((science["noTopic"],science["outsideCases"]),(37,2))
        self.assertEqual(self.report["standalone"], dict(route="#research/topic-110", publication=None,
                                                         variants=2, relatedQuestions=1))
        self.assertEqual(self.report["combined"], dict(topics=32, variants=303, projects=301, unlinkedVariants=37))
        self.assertEqual(self.report["catalog"]["topicVariantPairs"], science["topicVariantPairs"]+2)
        self.assertEqual(science["unresolved"],["05.04","08.04","15.02"])
        self.assertEqual(science["exactInternalQuestionMatches"],0)
        self.assertFalse(self.report["accepted"])
        self.assertEqual(self.report["newCalculations"],0)

    def test_interface(self):
        cases = [
            ("Portal.qrc",'alias="ScienceCatalog.json"','alias="unscreened.json"'),
            ("Portal.qrc",'web/ScienceCatalog.json','web/other.json'),
            ("Portal.qrc","</qresource>",'<file alias="extra.json">web/extra.json</file></qresource>'),
            ("main.cpp",'"/ScienceCatalog.json"','"/other.json"'),
            ("main.cpp",'"/guide.json", "application/json"','"/guide.json", "text/javascript"'),
            ("main.cpp",'loadContent(resources, !workspace.isEmpty())','loadContent(resources, false)'),
            ("main.cpp",'"/iris.js",','"/extra.json","application/json"}, {"/iris.js",'),
            ("web/index.html",'href="#research"','href="#fig5"'),
            ("web/portal.js","hash.startsWith('research/')","hash.startsWith('unknown/')"),
            ("web/portal.js","hash.startsWith('components/')","hash.startsWith('other/')"),
            ("web/research.js","book.statusLabels[x.status]","'Воспроизведено'"),
            ("web/research.js","w.sourceUrl","w.otherUrl"),
            ("web/research.js","x.limit","x.hidden"),
            ("web/research.js","fetch('/ScienceCatalog.json')","fetch('/api/runs')"),
            ("web/research.css","#research{","#research{background:url('example.dat');"),
        ]
        for n,(name,a,b) in enumerate(cases,1):
            with self.subTest(case=n):
                original = self.files[name]
                self.assertIn(a,original)
                with self.assertRaises(ValueError):
                    c.audit(c.ROOT,{**self.files,name:original.replace(a,b)})

    def test_edition(self):
        cases = (
            lambda b,w,t:t.update(status="reproduced"),
            lambda b,w,t:t.update(lesson="#iris2022"),
            lambda b,w,t:t.update(interpretation="Эксперимент полностью воспроизведён."),
            lambda b,w,t:t.update(url="https://neuromodeler.ru/?id=34"),
            lambda b,w,t:t.update(registered=False),
            lambda b,w,t:t.update(citedOnPage=False),
            lambda b,w,t:t.update(variants=[]),
            lambda b,w,t:w["experiments"].append(t),
            lambda b,w,t:b["works"].pop(),
            lambda b,w,t:w.update(ref=999),
            lambda b,w,t:w.update(sourceUrl="file:///synthetic"),
            lambda b,w,t:b.update(newCalculations=True),
            lambda b,w,t:b.update(notes={"private":"synthetic-not-approved"}),
            lambda b,w,t:b["statusLabels"].update(records="Новый расчёт"),
        )
        file = "web/ScienceCatalog.json"
        for n,change in enumerate(cases,1):
            with self.subTest(case=n):
                book = json.loads(self.files[file])
                work = book["works"][0]
                change(book,work,work["experiments"][0])
                # Keep the original JSON layout so a no-op cannot pass by reformatting alone.
                self.assertNotEqual(book,json.loads(self.files[file]))
                with self.assertRaises(ValueError):
                    c.audit(c.ROOT,{**self.files,file:json.dumps(book,indent=2,ensure_ascii=False)+"\n"})

    def test_closed_output(self):
        docs = c.ROOT/"Docs/ResearchPortal"
        refs = c.read(docs/"Bibliography.json")["records"]
        internal = c.read(docs/"Studies.json")["studies"]
        result = json.dumps(self.report,ensure_ascii=False)
        self.assertEqual({w["ref"] for w in self.report["science"]["works"]},c.PUBLIC)
        self.assertFalse(any(r["citation"] in result for r in refs))
        self.assertFalse(any(v and v in result for s in internal for v in
                             [s["title"],s["id"],s["question"],s["method"],*s["data"]]))
        self.assertFalse(any(prefix in result for prefix in ("file:","Docs/","Bin/","Reports/","http:","https:")))


if __name__ == "__main__":
    unittest.main()

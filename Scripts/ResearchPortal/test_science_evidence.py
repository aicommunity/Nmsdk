"""Pin the initial end-to-end catalog review independently from later revisions."""
import unittest

import science_coverage as c
from test_manual_evidence import check_sha

REQUESTS = {"/", "/ScienceCatalog.json", "/archive/Fig5.json", "/archive/Iris2022.json", "/guide.css",
            "/iris.css", "/iris.js", "/portal.css", "/portal.js", "/plot.js", "/research.css", "/research.js"}


class ScienceEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = c.read(c.ROOT/"Docs/ResearchPortal/ScienceEvidence.json")

    def test_scopes(self):
        record = self.data
        self.assertEqual((record["scope"], record["coverage"], record["status"]), ("11.02", "partial", "passed"))
        report = record["regression"]
        self.assertEqual((len(set(report["tests"])), report["python"]), (17, 434))
        self.assertEqual(sorted(record["labelCorrection"]["tests"]),
                         ["ResearchPortal.Research.chromium", "ResearchPortal.Research.firefox"])
        for digest in [report["logSha256"], record["initialLabelMismatch"], record["catalogSha256"],
                       record["labelCorrection"]["logSha256"], *record["scripts"].values()]:
            check_sha(digest)
        review, archive, audit = (record[k] for k in ("source", "archive", "coverageAudit"))
        self.assertEqual(review["catalogSha256"], archive["catalogSha256"])
        self.assertEqual((review["primaryCopies"], review["groups"], len(set(review["negative"])),
                          review["inputs"], review["newCalculations"]), (12, 49, 20, 392, 0))
        self.assertEqual(archive["neuron"], dict(archives=29, ticks=307695, cells=2650124, channels=65, points=34))
        self.assertEqual(archive["trainingInputChecks"], 131)
        self.assertEqual(archive["site"], dict(pages=27, bibliography=True, tablePages=[86,107,116], citationChecks=49))
        self.assertEqual(archive["review"], [])
        self.assertEqual(audit["science"]["statuses"], review["statuses"])
        self.assertEqual(audit["science"]["practice"], review["existingLessons"])
        self.assertEqual(audit["crossCheck"]["locations"], 43)
        self.assertEqual(review["pageIndexMismatch"], archive["oneWayLinks"])
        self.assertEqual(audit["combined"], dict(topics=32, variants=303, projects=301, unlinkedVariants=37))
        self.assertFalse(audit["accepted"])
        self.assertEqual(audit["newCalculations"], 0)

    def test_offline(self):
        for label, qt in (("local","5.15.2"), ("L11","5.15.3"), ("L12","6.2.4")):
            host = self.data["hosts"][label]
            self.assertEqual(host["qt"], qt)
            check_sha(host["exe"])
            if label != "local":
                check_sha(host["packet"])
                check_sha(host["reports"])
                self.assertEqual(host["inputs"], 498)
            for name in ("chromium", "firefox"):
                row = host["browsers"][name]
                self.assertEqual(row["requests"], sorted(REQUESTS))
                self.assertEqual(row["catalog"], self.data["catalogSha256"])
                self.assertEqual(row["visits"], {"320":49, "1280":49})
                self.assertEqual(row["widths"], [320,390,940,1024,1360])
                self.assertEqual(set(row["shots"]), {"catalog", "cable-320", "cable-1360", "measurement-320",
                                                     "measurement-1280", "solution-320", "solution-1280"})
                for digest in (row["report"], *row["shots"].values()):
                    check_sha(digest)


    def test_interpretations(self):
        item = c.read(c.ROOT/"Docs/ResearchPortal/ScienceDecisionEvidence.json")
        self.assertEqual((item["scope"], item["status"], item["progress"], item["simulation"]),
                         ("11.02", "passed", "tab only", False))
        self.assertEqual(item["catalogSha256"], self.data["catalogSha256"])
        self.assertEqual(item["content"], dict(tables=44, conditionsOnly=["15.01", "23.01", "30.05", "31.01", "31.02"],
                                               options=147, uniqueFeedback=147, positions=[16,16,17]))
        self.assertEqual(item["control"], dict(wrongKeys=98, damagedItems=7, changedSources=2))
        suite = item["regression"]
        self.assertEqual((len(set(suite["tests"])), suite["python"]), (17, 446))
        for key in ("decisionsSha256", "testSha256", "browserSha256", "decisionReview"):
            check_sha(item[key])
        check_sha(suite["logSha256"])
        for label, qt in (("local", "5.15.2"), ("L11", "5.15.3"), ("L12", "6.2.4")):
            host = item["hosts"][label]
            self.assertEqual(host["qt"], qt)
            check_sha(host["exe"])
            if label != "local":
                self.assertEqual(host["inputs"], 499)
                check_sha(host["packet"])
                check_sha(host["reports"])
            for name in ("chromium", "firefox"):
                row = host["browsers"][name]
                self.assertEqual(row["requests"], sorted(REQUESTS | {"/ScienceDecisions.json"}))
                self.assertEqual(row["catalog"], item["catalogSha256"])
                self.assertEqual(row["answers"], {width: {"ok":49, "retry":98} for width in ("320","1280")})
                self.assertEqual(row["rejected"], ["source", "duplicate", "range", "missing"])
                self.assertEqual(row["visits"], {"320":49, "1280":49})
                self.assertEqual(set(row["shots"]), {"catalog", "cable-320", "cable-1360", "measurement-320",
                                                     "measurement-1280", "solution-320", "solution-1280",
                                                     "reason-320", "reason-1280"})
                for digest in (row["report"], *row["shots"].values()):
                    check_sha(digest)


if __name__ == "__main__":
    unittest.main()

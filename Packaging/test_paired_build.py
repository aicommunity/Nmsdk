"""Cross-check the archived 0.0.0.24 trial, never awarding release or installation credit."""
from pathlib import Path
import json
import unittest

from developer_payload import BUILD24
from layout import digest, sha

DOC = Path(__file__).resolve().parents[1] / "Docs" / "ResearchPortal"


class PairedBuild(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((DOC / "PairedBuild.json").read_bytes())

    def test_components_and_native_kits(self):
        raw = (DOC / "SharedBuild.json").read_bytes()
        shared = json.loads(raw)
        self.assertEqual(self.report['shared'], digest(raw))
        self.assertEqual(self.report['source'], BUILD24.snapshot)
        self.assertEqual(self.report['version'], BUILD24.version)
        for key in ('installed', 'releaseAuthorized', 'externalDownload'):
            self.assertIs(self.report[key], False)
        for system in ('windows', 'linux'):
            record = self.report['systems'][system]
            media, dev = record['media'], record['developer']
            self.assertEqual(media['prepared'], shared['systems'][system]['prepared'])
            self.assertEqual(media['standalone'], shared['systems'][system]['standalone'])
            self.assertEqual(media['parts'], 12)
            self.assertEqual(media['version'], BUILD24.version)
            self.assertEqual(media['snapshot'], BUILD24.snapshot)
            self.assertIs(media['releaseAuthorized'], False)
            self.assertEqual(media['archives'], record['readback']['archives'])
            self.assertEqual(media['files'], record['readback']['files'])
            self.assertEqual(media['layout'], record['readback']['layout'])
            self.assertEqual(set(media['archives']), {'Lite', 'Full'})
            for archive in media['archives'].values():
                self.assertTrue(sha(archive['sha256']))
            self.assertEqual(dev['sdk']['applicationLabel'], media['version'])
            self.assertEqual(dev['part']['path'], 'payload/developer.zip')
            for key in ('kit', 'index'):
                self.assertEqual(record['relink'][key], getattr(BUILD24, system + '_' + key))

    def test_linux_lite_course_adds_developer(self):
        trial = json.loads((DOC / "LinuxLiteTrial.json").read_bytes())
        system = self.report["systems"]["linux"]
        media = system["media"]
        self.assertEqual(trial["archive"], media["archives"]["Lite"])
        self.assertEqual(trial["layout"], media["layout"])
        self.assertTrue(trial["loopback"])
        self.assertEqual(trial["client"], "unmodified Lite")
        self.assertFalse(any(trial[k] for k in ("releaseAuthorized", "external", "systemTrustChanged", "cleanSystem")))
        course, added = trial["steps"]
        for step, action, selected, parts, files, size in (
            (course, "install", "course", "common course portal services", 74, 65573861),
            (added, "change", "course,developer", "designer console developer", 746, 419157046),
        ):
            reply = step["reply"]
            self.assertTrue(reply["ok"] and reply["portal"] and reply["testPackage"])
            self.assertEqual((reply["operation"], reply["requested"]), (action, selected))
            self.assertEqual((reply["mode"], reply["version"], reply["pin"]), ("lite", media["version"], media["layout"]))
            self.assertEqual((reply["files"], step["verified"]), (files, files))
            self.assertEqual(reply["downloadBytes"], size)
            requests = step["requests"]
            self.assertCountEqual([r["path"] for r in requests], [f"/trial/payload/{p}.zip" for p in parts.split()])
            self.assertTrue(all(r["tls"] == "TLSv1.3" and sha(r["sha256"]) for r in requests))
            self.assertEqual(sum(r["bytes"] for r in requests), size)
        self.assertEqual(course["reply"]["installed"], "course")
        self.assertEqual(added["reply"]["automatic"], "designer,console")
        self.assertEqual(added["reply"]["installed"], "designer,console,course,developer")
        dev, = [r for r in added["requests"] if r["path"].endswith("/developer.zip")]
        self.assertEqual(dev["sha256"], system["developer"]["part"]["sha256"])
        self.assertTrue(trial["check"]["ok"])
        self.assertEqual(trial["check"]["activation"], added["reply"]["activation"])
        after = trial["after"]
        self.assertFalse(after["mediumMounted"])
        self.assertEqual({k:v["status"] for k,v in after["routes"].items()},
                         {"/":200, "/course.json":200, "/ScienceCatalog.json":404, "/dispatch.js":404, "/api/runs":404})
        full = json.loads((DOC / "FullTrials.json").read_bytes())["systems"]["linux"]
        self.assertEqual(after["routes"]["/course.json"]["sha256"], full["web"]["routes"]["/course.json"])
        control = json.loads((DOC / "LinuxPracticeFull.json").read_bytes())["cases"]["Control"]
        self.assertEqual(after["source"], control["source"])
        self.assertEqual((after["log"], after["samples"]), (control["save"]["sha256"], control["save"]["samples"]))

    def test_distinct_changes_to_the_pulse_class(self):
        active = [2, 3, 4, 10, 11, 12, 18, 19, 20]
        systems = self.report['systems']
        windows = systems['windows']['relink']['measurements']
        for variant, level in [('control', .75), ('half', .375)]:
            run = windows[variant]
            self.assertEqual((run['activeTicks'], run['amplitude'], run['ticks']), (active, level, 24))
            self.assertTrue(run['inputsUnchanged'])
        linux = systems['linux']['relink']['measurements']
        for variant, offset in [('original01', 0), ('changed01', 1), ('restored01', 0)]:
            run = linux[variant]['readback']
            self.assertEqual(run['samples'], [.75 if i + offset in active else 0 for i in range(24)])
            self.assertEqual(run['different'], [1, 4, 9, 12, 17, 20] if offset else [])
            self.assertTrue(run['inputsUnchanged'])
        self.assertEqual(linux['original01']['images'], linux['restored01']['images'])
        self.assertNotEqual(linux['original01']['images'], linux['changed01']['images'])

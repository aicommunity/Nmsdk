"""Verify the embedded guide independently of a running Qt application."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest
import xml.etree.ElementTree as ET

from console_help import GROUPS as OPTIONS, guide
from guide_bundle import Body, GROUPS, ROOT, compile_guide
from inventory import json_object


class Targets(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.names = []
        self.feed(path.read_text(encoding="utf-8-sig"))
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == "a" and "name" in dict(attrs):
            self.names.append(dict(attrs)["name"])


class CompiledGuide(unittest.TestCase):
    def test_exact_package(self):
        book, data, resource = compile_guide()
        base = ROOT/"App/ResearchPortal"
        self.assertEqual((base/"web/guide.json").read_text(encoding="utf-8"), data)
        self.assertEqual((base/"Guide.qrc").read_text(encoding="utf-8"), resource)
        self.assertEqual(list(book["pages"]), [key for _, group in GROUPS for key in group.split()])
        self.assertEqual((36, 395, 10), (len(book["pages"]), sum(len(p["entries"]) for p in book["pages"].values()),
                                         len(book["figures"])))
        from test_gui_start import KEYS
        self.assertEqual(book["guiSwitches"], KEYS)
        from test_service_start import SWITCHES
        self.assertEqual(book["serviceSwitches"], SWITCHES)
        self.assertNotIn("<script", data.lower())

    def test_console_and_dialog_targets_in_both_languages(self):
        root = ROOT/"Bin/Help"
        expected = {key: "console.html#"+section for section, keys in OPTIONS.items() for key in keys.split()}
        self.assertEqual(len(expected), 34)
        self.assertEqual(json.loads((root/"console-keys.json").read_bytes(), object_pairs_hook=json_object), expected)
        self.assertEqual(expected["-s"], "console.html#run")
        self.assertEqual(expected["-S"], "console.html#save")
        mapping = json.loads((ROOT/"Tests/Integration/GUI/RunHelpTopics.json").read_bytes(),
                             object_pairs_hook=json_object)
        self.assertEqual(len(mapping), 66)
        self.assertEqual(mapping["nmApplicationRun"], "portal-runs.html#application")
        self.assertEqual(mapping["nmBackgroundQueue"], "portal-runs.html#queue")
        self.assertEqual({mapping[key] for key in ("nmApplicationConfirm", "nmConfirmYes", "nmConfirmBack")},
                         {"portal-runs.html#confirm"})
        locales = []
        for lang in ("ru", "en"):
            guide(root, lang, expected)
            localized = {}
            for _, group in GROUPS:
                for key in group.split():
                    path = root/lang/(key+".html")
                    self.assertTrue(path.is_file())
                    entries = Targets(path).names
                    self.assertEqual(len(set(entries)), len(entries))
                    localized[path.name] = set(entries)
            self.assertEqual(sum(map(len, localized.values())), 262)
            locales.append(localized)
            for url in set(mapping.values()) | set(expected.values()):
                filename, anchor = url.split("#")
                self.assertIn(anchor, localized[filename])
            for filename in ("index.html", "designer.html"):
                html = (root/lang/filename).read_text(encoding="utf-8-sig")
                for page in ("portal-runs", "console"):
                    self.assertIn('href="'+page+'.html"', html)
        self.assertEqual(*locales)

    def test_designer_forms(self):
        manifest = ROOT/"Tests/Integration/GUI/DesignHelpTopics.json"
        targets = json.loads(manifest.read_bytes(), object_pairs_hook=json_object)
        expected = set()
        skip = {"unplaced": [], "hidden": [], "disabled": []}
        runtime = {"actionStartChannel": "startSelectedChannelAction",
                   "actionPauseChannel": "pauseSelectedChannelAction"}
        for file in ("UGEngineControllWidget", "UCalculationChannelsWidget"):
            tree = ET.parse(ROOT/"Rdk/GUI/Qt"/(file+".ui"))
            placed = {x.get("name") for x in tree.findall(".//addaction")}
            for command in tree.findall(".//action"):
                name = command.get("name")
                if file == "UCalculationChannelsWidget":
                    # The toolbar and context menu are assembled in C++.
                    expected.add(runtime.get(name, name))
                elif name not in placed:
                    skip["unplaced"].append(name)
                elif command.findtext("./property[@name='visible']/bool") == "false":
                    skip["hidden"].append(name)
                elif name != "actionCopyConfigFolderPath" and command.findtext("./property[@name='enabled']/bool") == "false":
                    skip["disabled"].append(name)
                else:
                    expected.add(name)
        self.assertEqual(set(targets), expected)
        self.assertEqual({key: len(rows) for key, rows in skip.items()}, {"unplaced": 15, "hidden": 13, "disabled": 4})
        self.assertEqual(targets["actionCloneCh"], targets["actionCloneChannel"])
        self.assertEqual(targets["actionStep"], "designer.html#run")
        for topic in set(targets.values()):
            filename, _, anchor = topic.partition("#")
            for lang in ("ru", "en"):
                path = ROOT/"Bin/Help"/lang/filename
                self.assertTrue(path.is_file())
                if anchor:
                    self.assertIn(anchor, Targets(path).names)

    def test_typed_nodes(self):
        body = Body("sample.html", '<body><h1>A</h1><h2><a name="entry"></a>B</h2>'
                    '<pre> A &amp; B\n  C</pre><p><a href="#entry">Return</a></p></body>')
        self.assertEqual(body.links, [("sample", "entry")])
        self.assertEqual(body.roots[1], ["h2", "entry", ["B"]])
        self.assertEqual("".join(body.roots[2][2]), " A & B\n  C")
        self.assertTrue(re.fullmatch(r"[a-f0-9]{16}", body.roots[0][1]))

    def test_non_manual_content_is_rejected(self):
        for fragment in ('<p class="other">A</p>', '<h4>Missing parent</h4>', '<p><em>X</p></em>',
                         '<h2><a name="a/b"></a>B</h2>', '<h2><a name="z">B</a></h2>',
                         '<p><a href="other.txt">Link</a></p>', '<img src="training/catalog.png" alt="">',
                         '<img src="training/new.png" alt="Other">', '<a href="https://example.org">Link</a>',
                         '<p>dr&#97;ft</p>', '<h2>Repeated</h2><h2>Repeated</h2>'):
            with self.subTest(fragment=fragment), self.assertRaises(ValueError):
                Body("sample.html", "<body><h1>Sample</h1>"+fragment+"</body>")

    def test_invalid_manual_does_not_change_the_allowlist(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            help_dir = root/"Bin/Help"
            shutil.copytree(ROOT/"Bin/Help/ru", help_dir/"ru")
            keys = help_dir/"console-keys.json"
            original = (ROOT/"Bin/Help/console-keys.json").read_text(encoding="utf-8")
            keys.write_text(original, encoding="utf-8")
            (help_dir/"ru/extra.html").write_text("<body><h1>Extra</h1></body>", encoding="utf-8")
            self.assertNotIn("extra", compile_guide(root)[0]["pages"])
            index = help_dir/"ru/index.html"
            text = index.read_text(encoding="utf-8-sig")
            for target in ("extra.html", "console.html#missing"):
                index.write_text(text.replace('href="console.html"', 'href="'+target+'"'), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Unknown guide target"):
                    compile_guide(root)
            index.write_text(text, encoding="utf-8")
            for wrong in (original.replace("console.html#save", "console.html#missing"),
                          original.replace("{", '{"-s": "console.html#save",', 1)):
                keys.write_text(wrong, encoding="utf-8")
                with self.assertRaises(ValueError):
                    compile_guide(root)
            keys.write_text(original, encoding="utf-8")
            (help_dir/"ru/training/catalog.png").write_bytes(b"not a PNG")
            with self.assertRaisesRegex(ValueError, "Invalid manual image"):
                compile_guide(root)


if __name__ == "__main__":
    unittest.main()

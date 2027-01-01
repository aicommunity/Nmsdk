"""Verify the offline service startup chapter. No subprocess, service or network requests."""
from collections import Counter
from hashlib import sha256
from html import unescape
from pathlib import Path
import re
import unicodedata
import unittest
from urllib.parse import unquote

from gui_commands import LEX
from guide_bundle import Body, ROOT
from inventory import require

PAGES = Path(__file__).resolve().parents[2]/"Bin/Help"
APP = ROOT/"App/ResearchPortal"
ENTRY = {"Portal": "main.cpp", "Dispatcher": "DispatcherMain.cpp", "Compute": "ComputeMain.cpp"}
# Public command-line contract. Each value names the argument placeholder used by Qt.
PUBLIC = {
    "Portal": {"port": "number", "data-dir": "folder", "workspace": "absolute-directory"},
    "Dispatcher": {"workspace": "folder", "console": "executable", "fig5": "folder", "data-dir": "folder",
                   "gui": "executable", "iris2022": "folder", "servers": "file"},
    "Compute": {"config": "file", "workspace": "directory", "console": "file", "fig5": "directory"},
}
DEFAULT = {"port": '"18724"', "data-dir": 'QCoreApplication::applicationDirPath()+"/data"'}
TOPICS = {
    "info": "--help -h -? --help-all",
    "portal": "--port --data-dir --workspace",
    "dispatcher": "--workspace --console --fig5 --data-dir",
    "optional": "--gui --iris2022",
    "compute": "--config --workspace --console --fig5",
    "servers": "--servers",
    "recovery": "",
}
SWITCHES = {key: [part for part, group in TOPICS.items() if key in group.split()]
            for keys in TOPICS.values() for key in keys.split()}
BUTTONS = ("Публикации", "Управление", "Начать с паузы", "Запустить исходный Fig5", "Открыть копию Fig5",
           "Новая серия…", "Серверы локальной сети", "Проверить совместимость", "Открыть общий проект",
           "Подготовить расчёт", "Сверить команду", "Повторить ту же команду")
EXAMPLES = (
    ("portal", "Portal", "port data-dir"),
    ("dispatcher", "Dispatcher", "workspace console fig5"),
    ("dispatcher", "Portal", "workspace"),
    ("compute", "Compute", "config workspace console fig5"),
    ("servers", "Dispatcher", "workspace console fig5 servers"),
)


def read(path):
    return path.read_text(encoding="utf-8-sig")


def public_options(program, cpp):
    """Only direct, reviewed Qt registrations count. Ignore the pre-parser entry points."""
    code = "".join(m[0] for m in LEX.finditer(cpp) if not m[0].startswith(("//", "/*")))
    start, end = "QCommandLineParserparser;", "parser.process(app);"
    require(code.count(start) == code.count(end) == 1, "changed Qt parser")
    body = code.split(start)[1].split(end)[0]
    body = re.sub(r'QStringLiteral\(("(?:\\.|[^"\\])*")\)', r'\1', body)
    head = re.match(r'parser\.setApplicationDescription\("[^"]*"\);parser\.addHelpOption\(\);', body)
    require(head, "expected standard Qt help")
    body = body[head.end():]
    # The installer uses a private stdin channel. Only the exact hidden switch is exempt
    # from the public operator guide. Still reject other registrations or visibility changes.
    if program in ("Portal", "Dispatcher"):
        private = ('QCommandLineOptionmanaged("setup-session","Use private setup control pipes.");'
                   'managed.setFlags(QCommandLineOption::HiddenFromHelp);parser.addOption(managed);')
        require(body.endswith(private), "changed setup-session registration")
        body = body[:-len(private)]
    declarations = {}
    while body:
        item = re.match(r'parser\.addOption\(\{"([a-z0-9-]+)","[^"]*","([a-z-]+)"(?:,([^}]+))?\}\);', body)
        require(item, "unreviewed declaration or conditional option")
        key, value, default = item.groups()
        require(key not in declarations and default == DEFAULT.get(key), "duplicate key or changed default")
        declarations[key] = value
        body = body[item.end():]
    require(declarations == PUBLIC[program], program+" options changed")
    if program != "Portal":
        required = re.search(r'for\(constauto\*key:\{([^}]+)\}\)', code.split(end)[1])
        fields = {"workspace", "fig5", "console"}
        if program == "Compute":
            fields.add("config")
        require(required and set(re.findall(r'"([a-z0-9-]+)"', required[1])) == fields,
                "required service paths changed")
    return set(declarations)


def canonical(block, windows):
    # Compare exact command vectors, never interpret shell or HTML input as code.
    first, command = unescape(block).split("\n", 1)
    if windows:
        require(first == r'$nm="$HOME\NM-Lab"' and command.startswith("& "), "PowerShell home or invocation")
        command = command[2:].replace(" " + chr(96) + "\n    ", " ").replace("\\", "/")
    else:
        require(first == 'nm="$HOME/NM-Lab"', "Bash home")
        command = command.replace(" \\\n    ", " ")
    return command


def chapter(text, lang):
    body = Body("service-start.html", text)
    require(body.page.anchors == list(TOPICS) and len(body.page.entries) == 8 and
            f'<html lang="{lang}">' in text, "unexpected section order or language")
    chunks = re.split(r'<h2><a name="([a-z-]+)"></a>[^<>]+</h2>', text)
    sections = dict(zip(chunks[1::2], chunks[2::2]))
    names = {p: re.findall(r"<code>(--?[\w?-]+)</code>", s) for p, s in sections.items()}
    require(names == {p: keys.split() for p, keys in TOPICS.items()}, "missing, misplaced or repeated switch")
    for raw in (text, re.sub(r"<[^>]*>", "", text)):
        clean = unicodedata.normalize("NFKC", unquote(unescape(raw)))
        clean = "".join("-" if unicodedata.category(c) == "Pd" else c for c in clean
                        if unicodedata.category(c) != "Cf")
        require(set(re.findall(r"--[\w?-]+|(?<![\w-])-[a-zA-Z?](?![\w-])", clean)) == set(SWITCHES),
                "nonpublic switch")
        require(not re.search(r"\b\d{1,3}(?:\.\d{1,3}){3}\b|https?://|BEGIN [A-Z ]*KEY", clean, re.I),
                "address or credentials in chapter")
    blocks = [(part, b) for part, chunk in sections.items()
              for b in re.findall(r'<pre class="sh">(.*?)</pre>', chunk, re.S)]
    require(len(blocks) == text.count("<pre") == 2*len(EXAMPLES), "missing or extra example")
    for i, (part, program, fields) in enumerate(EXAMPLES):
        for j, suffix in enumerate((".exe", "")):
            paths = {"port": "0", "data-dir": '"$nm/portal/data"', "fig5": '"$nm/Fig5"',
                     "console": f'"$nm/runtime/NeuroModelerConsole{suffix}"',
                     "config": '"$nm/settings/service.json"', "servers": '"$nm/settings/client.json"',
                     "workspace": '"$nm/compute"' if program == "Compute" else '"$nm/queue"'}
            expected = f'"$nm/portal/NeuroModeler{program}{suffix}"'
            expected += "".join(" --"+key+" "+paths[key] for key in fields.split())
            section, block = blocks[2*i+j]
            require(section == part and canonical(block, j == 0) == expected, "example changed "+part)
    for snippet in ('--gui "$nm/runtime/NeuroModeler"', '--gui "$nm\\runtime\\NeuroModeler.exe"',
                    '--iris2022 "$nm/Iris2022"', '--iris2022 "$nm\\Iris2022"'):
        require("<code>"+snippet+"</code>" in sections["optional"], "optional argument changed")
    for phrase in (*BUTTONS, "18724", "65535", "3200", "READY", "NMSDK_PORTAL_NETWORK=ON",
                   "Fig5.dat", "Fig5.json", "Iris2022.json", "input_data.txt"):
        require(phrase in text, "missing reference: "+phrase)


class ServiceStart(unittest.TestCase):
    def test_registration(self):
        for program, filename in ENTRY.items():
            src = read(APP/filename)
            keys = public_options(program, src)
            sections = {"Portal": ["portal"], "Dispatcher": ["dispatcher", "optional", "servers"],
                        "Compute": ["compute"]}[program]
            self.assertEqual(Counter("--"+k for k in keys), Counter(k for p in sections for k in TOPICS[p].split()))
            for extra in ('parser.addOption({"fixture","Test","folder"});',
                          'parser.addOption({"workspace","Test","folder"});',
                          'parser.addVersionOption();', '#ifdef OTHER\nparser.addHelpOption();\n#endif\n'):
                changed = src.replace("parser.process(app);", extra+"parser.process(app);")
                self.assertNotEqual(src, changed)
                with self.assertRaises(ValueError):
                    public_options(program, changed)

    def test_setup_session_stays_private(self):
        for program in ("Portal", "Dispatcher"):
            src = read(APP/ENTRY[program])
            for old, new in (("HiddenFromHelp", "ShortOptionStyle"),
                             ('"setup-session"', '"other-session"'),
                             ("parser.addOption(managed);", ""),
                             ("parser.addOption(managed);", "parser.addOption(managed);" * 2)):
                with self.subTest(program=program, change=old), self.assertRaises(ValueError):
                    public_options(program, src.replace(old,new,1))
        for lang in ("ru", "en"):
            self.assertNotIn("setup-session", unescape(read(PAGES/lang/"service-start.html")))

    def test_chapters(self):
        for lang in ("ru", "en"):
            text = read(PAGES/lang/"service-start.html")
            chapter(text, lang)
            for before, after in (("--config</code>", "--console</code>"),
                                  ("--workspace</code>", "--workspace</code><code>--workspace</code>"),
                                  ("--port 0", "--port 18724"), ("$nm/compute", "$nm/queue"),
                                  ("</body>", "<p>&#45;&#45;fixture</p></body>"),
                                  ("</body>", "<p>--fi<b>xt</b>ure</p></body>"),
                                  ("</body>", "<p>--\u200bfixture</p></body>")):
                self.assertIn(before, text)
                with self.assertRaises(ValueError):
                    chapter(text.replace(before, after, 1), lang)

    def test_sources(self):
        for word in BUTTONS:
            self.assertIn(word, read(APP/"web/index.html"))
        checks = {
            "PortalServer.cpp": ["QHostAddress::LocalHost", "localDirectory(workspace)", "dispatcherName(workspace)"],
            "DispatcherMain.cpp": ['"READY\\n"', "computes.open(", 'folder.mkpath(".")'],
            "ComputeMain.cpp": ['"READY %u\\n"', "network::inspectProfile", "network::projectBundle", "compute.lock"],
            "ComputeClient.cpp": ["projectBundle(project_)", "clientSettings(path,"],
            "ComputeConfig.cpp": ['"NArticleNeuron"', '"NPGenerator"', '"UStatisticDoubleMatrix"', '"allowedNs"'],
            "RunQueue.cpp": ["dispatcher.lock", "workspace_changed"],
            "SharedProject.cpp": ["sharedCommand", "lookup", "result"],
            "CMakeLists.txt": ["NMSDK_PORTAL_NETWORK", "OpenSSL 3", "NeuroModelerCompute"],
        }
        for file, markers in checks.items():
            for marker in markers:
                self.assertIn(marker, read(APP/file), file+" "+marker)
        for doc, word in (("Dispatcher", "READY"), ("Opening", "--gui"), ("IrisPractice", "--iris2022"),
                          ("ServerSelection", "--servers"), ("SharedProject", "сегмента"),
                          ("ConnectionRecovery", "Сверить команду")):
            self.assertIn(word, read(ROOT/f"Docs/ResearchPortal/{doc}.md"))

    def test_approved_inputs(self):
        folders = ROOT/"Bin/Configs"
        allowed = re.findall(r'\{"([\w.]+)",\s*(\d+),\s*"([a-f0-9]{64})"\}', read(APP/"PilotDataReader.cpp"))
        self.assertEqual(sorted(name for name, *_ in allowed), ["Fig5.dat", "Fig5.json", "Iris2022.json"])
        for name, size, digest in allowed:
            data = ((folders/"NeuronLab/References" if name.endswith(".dat") else APP/"data")/name).read_bytes()
            self.assertEqual((len(data), sha256(data).hexdigest()), (int(size), digest))
        pattern = r'\{"([\w.]+)",\s*"([a-f0-9]{64})"(?:,\s*"(Data|View)")?\}'
        files = re.findall(pattern, read(APP/"RunFiles.cpp"))
        self.assertEqual([(name, folder) for name, _, folder in files],
                         [("Interface.xml", "View"), ("Model_00.xml", "Data"), ("Parameters_00.xml", "Data"),
                          ("README.md", ""), ("project.ini", "")])
        project = folders/"SpikeSamples/NM-Neurons/Article2022/Fig5"
        for name, digest, _ in files:
            self.assertEqual(sha256((project/name).read_bytes().replace(b"\r\n", b"\n")).hexdigest(), digest)
        iris = folders/"StructuralTraining/Catalog/Profiles/Iris2022"
        names = re.search(r"QStringList inputs=\{([^}]+)\}", read(APP/"IrisSeries.cpp"))[1]
        entries = re.findall(r'"([\w.]+)"', names)
        self.assertEqual(len(entries), 6)
        profile = b"\0".join((iris/name).read_bytes().replace(b"\r\n", b"\n") for name in entries)
        self.assertIn(sha256(profile).hexdigest(), read(APP/"IrisProtocol.h"))


if __name__ == "__main__":
    unittest.main()

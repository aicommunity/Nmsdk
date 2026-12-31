"""Check public desktop options and the bilingual guide. Never run the GUI or pasted commands."""
from html import unescape
from pathlib import Path
import re
import sys
import unicodedata
import unittest
from urllib.parse import unquote

from gui_commands import LEX
from guide_bundle import Body, ROOT, compile_guide
from inventory import require

# Deliberately independent of both the parser and the search index. Review additions by hand.
SECTIONS = {
    "info": "--help -h -? --help-all",
    "scenario": "--scenario --select-scenario",
    "project": "--config -c",
    "run": "--calc-time -t --start-calc -s --exit-after-calc -x",
    "watch": "--watch-debug",
}
KEYS = {key: section for section, group in SECTIONS.items() for key in group.split()}
LONG = {key for key in KEYS if key.startswith("--")}
VALUES = {"--config": "path", "--calc-time": "seconds", "--scenario": "id"}
ANCHORS = [*SECTIONS, "examples", "limits"]
HERE = Path(__file__).resolve().parents[2]
CPP = (ROOT/"App/NeuroModeler/main.cpp").read_text(encoding="utf-8-sig")
OPTION = re.compile(r"--[\w?-]+|(?<![\w-])-[a-zA-Z?](?![\w-])")
# A declaration, its visibility flag and its registration must be in the same branch.
PARAMS = r'(?P<names>(?:QStringList\(\)(?:<<")[-a-z0-9]+"(?:<<"[-a-z0-9]+")*|"[-a-z0-9]+")),' \
         r'"(?:\\.|[^"\\])*"(?:,"(?P<value>\w+)")?'
NAMED = re.compile(r'(?:const)?QCommandLineOption(?P<var>\w+)\(' + PARAMS +
                   r'\);(?P<hidden>(?P=var)\.setFlags\(QCommandLineOption::HiddenFromHelp\);)?')
INLINE = re.compile(r'parser\.addOption\(QCommandLineOption\(' + PARAMS + r'\)\);')
REGISTER = re.compile(r'parser\.addOption\((\w+)\);')


def verify_cpp(raw):
    """Fail closed on unrecognised parser calls, aliases and preprocessor branches."""
    tokens = [m[0] for m in LEX.finditer(raw) if not m[0].startswith(("//", "/*"))]
    text = "".join(tokens)
    beginning = "QCommandLineParserparser;"
    first, last = "parser.addHelpOption();", "parser.process(a);"
    for marker in (beginning, first, last):
        require(text.count(marker) == 1, "unexpected parser layout")
    start = text.index(beginning) + len(beginning)
    description = text[start:text.index(first)]
    require(description.count("parser.") == 1 and
            re.search(r'parser\.setApplicationDescription\(("[^"]*"|description)\);$', description),
            "unexpected parser setup")
    require(flags(description) <= set(SECTIONS["info"].split()), "unreviewed key in Qt help text")
    require("parser.add" not in text[:start] + text.split(last)[1], "options outside reviewed block")
    body = text.split(first)[1].split(last)[0]
    keys, values = set(SECTIONS["info"].split()), {}
    names, pending, hidden = set(), {}, set()
    guarded = False
    while body:
        guard = "#ifdefNMSDK_GUI_PRESENCE"
        if body.startswith(guard) or body.startswith("#endif"):
            require(not pending and guarded == body.startswith("#endif"), "conditional registration")
            guarded = not guarded
            body = body[len(guard if guarded else "#endif"):]
            continue
        decl = NAMED.match(body)
        direct = INLINE.match(body)
        use = REGISTER.match(body)
        if use:
            require(use[1] in pending, "registration without a unique declaration")
            group, value, private = pending.pop(use[1])
            size = use.end()
        else:
            match = decl or direct
            require(match, "unexpected CLI definition")
            aliases = re.findall(r'"([^"]+)"', match["names"])
            group = [("-" if len(k) == 1 else "--") + k for k in aliases]
            require(len(set(group)) == len(group), "repeated alias")
            size, value, private = match.end(), match["value"], bool(decl and decl["hidden"])
            if decl:
                require(decl["var"] not in names, "repeated declaration")
                names.add(decl["var"])
                pending[decl["var"]] = (group, value, private)
                body = body[size:]
                continue
        require(not (set(group) & (keys | hidden)), "conflicting key")
        if private:
            hidden.update(group)
        else:
            require(not guarded, "conditional public options require a separate review")
            keys.update(group)
            if value:
                values.update({key: value for key in group if key.startswith("--")})
        body = body[size:]
    require(not pending and not guarded and keys == set(KEYS) and values == VALUES, "public keys or arguments changed")
    return hidden


def flags(text):
    text = unicodedata.normalize("NFKC", unquote(unescape(text)))
    text = "".join("-" if unicodedata.category(c) == "Pd" else c for c in text
                   if unicodedata.category(c) != "Cf")
    return set(OPTION.findall(text))


def verify_page(lang, text):
    body = Body("gui-start.html", text)
    require(f'<html lang="{lang}">' in text and body.page.anchors == ANCHORS, "language or sections changed")
    sections = re.split(r'<h2><a name="([a-z-]+)"></a>[^<>]+</h2>', text)
    pairs = [(key, section) for section, part in zip(sections[1::2], sections[2::2])
             for key in re.findall(r'<code>(--?[\w?-]+)</code>', part)]
    require(len(pairs) == len(KEYS) and dict(pairs) == KEYS, "missing, misplaced or duplicate key")
    visible = re.sub(r"<[^>]*>", "", text)
    require(flags(visible) == set(KEYS) and not flags(text).difference(KEYS), "unreviewed command in guide")
    blocks = [unescape(block) for block in re.findall(r'<pre class="sh">(.*?)</pre>', text, re.S)]
    require(len(blocks) == 4 and blocks[0].endswith(r".\NeuroModeler.exe --scenario designer --config $ini --watch-debug")
            and blocks[2].endswith('./NeuroModeler --scenario designer --config "$ini" --watch-debug'),
            "inspection examples changed")
    quoted = '''$line = '--scenario designer --config "' + $ini + '"'''
    run = " --start-calc --calc-time 0.4 --exit-after-calc"
    require(blocks[1].startswith(quoted + run + "'\n")
            and blocks[1].endswith("-Wait -PassThru\n$p.ExitCode")
            and blocks[3] == './NeuroModeler --scenario designer --config "$ini"' + run + '\necho "$?"',
            "automation examples changed")
    for item in ("designer", "structural-training", "neuron-lab", "NeuroModeler.ini", "project.ini",
                 "AutoStartProjectFlag", "ExitAfterCalcFlag", "0,4", "8000", "3200"):
        require("<code>"+item+"</code>" in text or (item.isdigit() and item in text), "missing "+item)
    for target, section in body.links:
        require(section in ANCHORS if target == "gui-start" else
                not section and (ROOT/f"Bin/Help/{lang}/{target}.html").is_file(), "invalid link")


class DesktopLaunch(unittest.TestCase):
    @unittest.skipUnless(HERE == ROOT, "local pages checked before integration")
    def test_integration(self):
        for lang in ("ru", "en"):
            self.assertIn(f'"{lang}/gui-start.html"', CPP)
            index = (ROOT/f"Bin/Help/{lang}/index.html").read_text(encoding="utf-8-sig")
            self.assertEqual(index.count('href="gui-start.html"'), 1)
        self.assertIn("gui-start", compile_guide()[0]["pages"])

    def test_parser(self):
        verify_cpp(CPP)
        self.assertEqual(len(LONG), 9)

    def test_reject_unreviewed_parser(self):
        # Insert a synthetic private option in all builds and under a feature switch.
        mark = re.search(r"parser\s*\.\s*process\s*\(\s*a\s*\)\s*;", CPP).start()
        hidden = ('QCommandLineOption extra("fixture-extra","example");'
                  'extra.setFlags(QCommandLineOption::HiddenFromHelp);'
                  'parser.addOption(extra);')
        def add(text):
            return CPP[:mark] + text + CPP[mark:]
        self.assertIn("--fixture-extra", verify_cpp(add(hidden)))
        guarded = "#ifdef NMSDK_GUI_PRESENCE\n" + hidden + "\n#endif\n"
        self.assertIn("--fixture-extra", verify_cpp(add(guarded)))
        for change in (add('parser.addOption(QCommandLineOption("fixture-extra","example"));'),
                       add('parser.addHelpOption();'),
                       add(hidden.replace("HiddenFromHelp", "ShortOptionStyle")),
                       add(guarded.replace("HiddenFromHelp);", "HiddenFromHelp);\n#endif\n#ifdef OTHER")),
                       add(hidden.replace("fixture-extra", "watch-debug")),
                       add(hidden.replace("extra.setFlags(QCommandLineOption::HiddenFromHelp);", "")),
                       CPP.replace('"config"', '"config-new"'), CPP.replace('"seconds"', '"milliseconds"')):
            self.assertNotEqual(change, CPP)
            with self.assertRaises(ValueError):
                verify_cpp(change)

    def test_manual(self):
        hidden = verify_cpp(CPP)
        for lang in ("ru", "en"):
            text = (HERE/f"Bin/Help/{lang}/gui-start.html").read_text(encoding="utf-8-sig")
            verify_page(lang, text)
            for extra in (*hidden, "--fixture-service", "&#45;&#45;fixture", "--fi<b>xt</b>ure", "--\u200bfixture"):
                with self.assertRaises(ValueError):
                    verify_page(lang, text.replace("</body>", "<p>"+extra+"</p></body>"))
            for old, new in (("--scenario</code>", "--config</code>"), ("--calc-time 0.4", "--calc-time 0,4")):
                with self.assertRaises(ValueError):
                    verify_page(lang, text.replace(old, new))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--qt-help":
        text = Path(sys.argv[2]).read_text(encoding="utf-8-sig")
        require({k for k in flags(text) if k.startswith("--")} == LONG, "Qt help differs from reviewed long options")
        del sys.argv[1:]
    unittest.main()

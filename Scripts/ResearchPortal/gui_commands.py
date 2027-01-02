"""Source inventory of Qt command declarations in the three NeuroModeler workspaces."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

from inventory import NMSDK, check_content, git, json_object, require, unique

DESIGN, LAB, TRAIN = "designer", "neuron-lab", "structural-training"
WINDOWS = (DESIGN, LAB, TRAIN)
PULSE = "Libraries/Nmsdk-PulseLib"
FORM = "Rdk/GUI/Qt/UGEngineControllWidget.ui"
WATCH_HOST = "Rdk/GUI/Qt/UGEngineControlWidget.cpp"
MAIN = "App/NeuroModeler/main.cpp"
LAUNCHER = "App/NeuroModeler/ScenarioLauncher.cpp"
# Registry controls, not each component's custom editor or the full set of Qt dialogs.
DESIGNER_FILES = {
    "UGEngineControlWidget", "UGEngineControllWidget", "UGuiShellController",
    "UEngineControlStripWidget", "UModernDiagramContextMenu", "UModernDiagramNodeItem",
    "UModernDiagramWidget", "UModernDiagramContainerWidget", "UModernDiagramViewportManager",
    "UProjectDescriptionWindow",
}


def snapshot(root, revision):
    base = git(root, "rev-parse", "--verify", revision + "^{commit}").decode().strip()
    pins = {".": base}
    files = {}
    for repo in (".", "Rdk", PULSE):
        if repo == ".":
            names = [MAIN, LAUNCHER]
        else:
            pins[repo] = git(root, "rev-parse", base + ":" + repo).decode().strip()
            names = git(root / repo, "ls-tree", "-r", "--name-only", "-z", pins[repo],
                        "--", "GUI/Qt").decode().split("\0")
            if repo == PULSE:
                names = [n for n in names if n.startswith(("GUI/Qt/NeuronLab/", "GUI/Qt/StructuralTraining/"))]
            else:
                names = [n for n in names if PurePosixPath(n).stem in DESIGNER_FILES
                         or n.startswith("GUI/Qt/ExperimentCatalog/")]
            names = [n for n in names if n.endswith((".ui", ".cpp", ".h"))]
        require(names, "missing source tree: " + repo)
        request = "".join(f"{pins[repo]}:{n}\n" for n in names).encode()
        stream = io.BytesIO(git(root / repo, "cat-file", "--batch", data=request))
        for name in names:
            header = stream.readline().split()
            require(len(header) == 3 and header[1] == b"blob", "missing GUI source")
            text = stream.read(int(header[2])).decode("utf-8-sig")
            require(stream.read(1) == b"\n", "incomplete Git response")
            path = str(PurePosixPath(repo) / name)
            check_content(path)
            files[path] = text
    require(all(symbol in files[MAIN] for symbol in
                ("UGEngineControlWidget", "NeuronLabMainWindow", "StructuralTrainingMainWindow")),
            "workspace registration needs review")
    require(FORM in files, "missing designer form")
    return pins, files


def windows(path):
    if path in (MAIN, LAUNCHER):
        return WINDOWS
    if "/ExperimentCatalog/" in path:
        return (TRAIN,) if "ExperimentComparison" in path else (LAB, TRAIN)
    if "/NeuronLab/" in path:
        return (LAB,)
    if "/StructuralTraining/" in path:
        return (TRAIN,)
    return (DESIGN,)


def entry(path, text, pos, kind, api, **fields):
    line = text.count("\n", 0, pos) + 1
    column = pos - text.rfind("\n", 0, pos)
    return dict(id=f"{path}:{line}:{column}", source=path, line=line, column=column,
                windows=list(windows(path)), kind=kind, api=api, **fields)


def form_entries(path, text):
    root = ET.fromstring(text)
    nodes = root.findall(".//action")
    unique((n.attrib["name"] for n in nodes), "Qt actions")
    known = {n.attrib["name"] for n in nodes}
    menus = {n.attrib["name"] for n in root.findall(".//widget[@class='QMenu']")}
    placements = defaultdict(list)
    for widget in root.iter("widget"):
        for ref in widget.findall("addaction"):
            key = ref.attrib["name"]
            if key == "separator" or key in menus:
                continue
            require(key in known, "unresolved Qt action: " + key)
            placements[key].append(widget.attrib["name"])
    for node in nodes:
        key = node.attrib["name"]
        match = re.search(r'<action\s+name=["\']' + re.escape(key) + r'["\']', text)
        require(match, "Qt action without source line")
        label = node.findtext("./property[@name='text']/string")
        kind = "action" if placements[key] else "declaration"
        yield entry(path, text, match.start(), kind, "ui.action", name=key, label=label,
                    shortcut=node.findtext("./property[@name='shortcut']/string"),
                    placements=sorted(placements[key]))


# Each signature indicates the kind, caption index, object name index and shortcut index.
# Only apply helpers in files whose definitions have been reviewed.
LAB_BUTTON = ("button", 1, 3, None)
TOOL = ("button", 1, 0, None)
HELPERS = {
    "ScenarioLauncher": {"option": ("action", 1, None, None), "addLang": ("action", 1, None, None)},
    "UGEngineControlWidget": {"makeButton": ("button", 0, None, None)},
    "ExperimentCatalog": {"button": LAB_BUTTON},
    "NeuronLabMainWindow": {"button": LAB_BUTTON},
    "NeuronLabWorkspace": {"button": LAB_BUTTON},
    "Editors": {"button": LAB_BUTTON},
    "Series": {"button": LAB_BUTTON},
    "NeuronLabDiagram": {"tool": TOOL, "shortcut": ("shortcut", None, None, 0)},
    "StructuralTrainingMainWindow": {"make": ("button", 2, 1, None), "add": ("action", 1, 2, 4)},
    "PatternDatasetWidget": {"action": ("action", 0, None, 2), "button": TOOL},
    "TrainingMonitorWidget": {"button": TOOL},
    "StructuralTrainingWorkspace": {"button": TOOL, "tool": TOOL, "shortcut": ("shortcut", None, None, 1)},
    "HistoricalReplay": {key: ("button", 0, 1, None) for key in ("histCommand", "command")},
}
CONSTRUCTORS = {"QAction": "action", "QPushButton": "button", "QToolButton": "button",
                "QShortcut": "shortcut", "LabMenuButton": "button", "TrainingButton": "button",
                "CatalogCommand": "button"}
# Strings and comments are atomic. Track nested arguments including C++ lambda bodies.
LEX = re.compile(r'//[^\n]*|/\*.*?\*/|R"(?P<delim>\w*)\(.*?\)(?P=delim)"|'
                 r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\w+|->|::|\S', re.S)


def arguments(tokens, start):
    stack = []
    result = [[]]
    pairs = {"(": ")", "[": "]", "{": "}"}
    for i in range(start + 1, len(tokens)):
        token = tokens[i]
        if token == ")" and not stack:
            return ["".join(arg) for arg in result], i
        if token == "," and not stack:
            result.append([])
            continue
        if token in pairs:
            stack.append(pairs[token])
        elif token in pairs.values():
            require(stack and stack.pop() == token, "unbalanced command argument")
        result[-1].append(token)
    raise ValueError("unterminated command")


def literal(expr):
    if not expr:
        return None
    if not re.fullmatch(r'"(?:\\.|[^"\\])*"', expr):
        return None
    return json.loads(expr)


def caption(expr):
    if not expr:
        return None
    translated = re.fullmatch(r'(?:tr|trLab|trText|local|label|textFor|QStringLiteral|QString::fromUtf8)'
                               r'\(("(?:\\.|[^"\\])*")(?:,"(?:\\.|[^"\\])*")?\)', expr)
    if translated:
        return literal(translated[1])
    return literal(expr)


def key_name(expr):
    if not expr:
        return None
    if expr.startswith("QKeySequence(") and expr.endswith(")"):
        expr = expr[13:-1]
    return expr if re.fullmatch(r"(?:QKeySequence|Qt)::\w+", expr) else caption(expr)


def cpp_entries(path, text, omissions):
    stem = PurePosixPath(path).stem
    helpers = HELPERS.get(stem, {}) if path.endswith(".cpp") else {}
    matches = [m for m in LEX.finditer(text) if not m[0].startswith(("//", "/*"))]
    tokens = [m[0] for m in matches]
    for i, api in enumerate(tokens[:-1]):
        prev = tokens[i-1] if i else ""
        following = tokens[i+1]
        if api in CONSTRUCTORS and prev == "new":
            kind = CONSTRUCTORS[api]
            label_idx, name_idx, key_idx = (None, None, 0) if kind == "shortcut" else (0, None, None)
            start = i - 1
        elif following == "(" and api == "addAction":
            kind, label_idx, name_idx, key_idx, start = "action", 0, None, None, i
        elif following == "(" and api in helpers and prev not in ("->", ".", "::"):
            kind, label_idx, name_idx, key_idx = helpers[api]
            start = i
        else:
            continue
        args, end = arguments(tokens, i+1) if following == "(" else ([], i)
        first = args[0] if args else ""
        # F6 attaches the form's existing QAction to the Designer even when
        # its menu is hidden. Keep all other ui-> placements visible for review.
        if (path == WATCH_HOST and api == "addAction" and args == ["ui->actionWatchWindow"]
                and prev in (";", "{") and tokens[end+1:end+2] == [";"]):
            omissions["watch_placement"] += 1
            continue
        if api == "addAction" and len(args) == 1 and (
                first.startswith("add(") or first.endswith("toggleViewAction()")
                or re.fullmatch(r"(?:m_)?action[A-Z]\w*", first)
                or first in {"m_lightThemeAction", "m_darkThemeAction"}
                or first in {"action", "twin", "a", "saveAct", "homeAct"}):
            omissions["existing_action"] += 1
            continue
        if ((api in CONSTRUCTORS and first in {"title", "label", "key", "QKeySequence(key)"})
                or (api == "addAction" and first in {"title", "name", "label"} and stem in
                    {"ScenarioLauncher", "PatternDatasetWidget", "StructuralTrainingMainWindow"})
                or (api == "button" and first == "id")):
            omissions["helper_body"] += 1
            continue
        lhs = start
        while lhs >= 2 and tokens[lhs-1] in (".", "->"):
            lhs -= 2
        var = tokens[lhs-2] if lhs >= 2 and tokens[lhs-1] == "=" else None
        if api == "QToolButton" and ((stem == "NeuronLabDiagram" and var == "t")
                                      or (stem == "UGEngineControlWidget" and var == "button" and first == "panel")):
            omissions["helper_body"] += 1
            continue
        if api == "QAction" and var and var.startswith("actionSeparator"):
            omissions["separator"] += 1
            continue
        if api == "addAction" and var == "noRecent":
            omissions["placeholder"] += 1
            continue
        arg = lambda n: args[n] if n is not None and n < len(args) else None
        name, label = literal(arg(name_idx)), caption(arg(label_idx))
        key = key_name(arg(key_idx))
        if api == "addAction" and len(args) > 1 and args[-1].startswith("QKeySequence"):
            key = key_name(args[-1])
        if var and re.fullmatch(r"\w+", var):
            for j in range(end + 1, min(len(tokens)-3, end + (600 if var == "study" else 140))):
                if tokens[j] != var:
                    continue
                if tokens[j+1] == "=":
                    break
                if tokens[j+1] != "->" or tokens[j+3] != "(":
                    continue
                setter = tokens[j+2]
                if setter in ("setText", "setToolTip", "setShortcut", "setObjectName"):
                    vals, _ = arguments(tokens, j+3)
                    if setter == "setObjectName":
                        name = name or literal(vals[0])
                    elif setter == "setShortcut":
                        key = key or key_name(vals[0])
                    elif api in CONSTRUCTORS:
                        label = label or caption(vals[0])
                        if not label and vals[0].startswith("QCoreApplication::translate("):
                            label = literal(vals[0].rsplit(",", 1)[-1][:-1])
        if kind != "shortcut" and not label:
            kind = "dynamic"
        if api == "shortcut" and stem == "StructuralTrainingWorkspace":
            var = first
        row = entry(path, text, matches[start].start(), kind, api, name=name, label=label, shortcut=key)
        if var and re.fullmatch(r"[a-zA-Z_]\w*", var):
            row["variable"] = var
        if path == LAUNCHER and var == "dark":
            row["windows"] = [LAB, TRAIN]
        if stem == "NeuronLabMainWindow" and name == "neuronLabCopy":
            row["windows"] = [DESIGN]
        yield row

# Editorial candidates. A valid hyperlink does not establish coverage by the guide.
TOPICS = {
    DESIGN: {
        "designer.html#save": "actionSaveConfig",
        "getting-started.html": "actionCreateConfig actionLoadConfig actionStart actionPause",
        "channels-widget.html": "actionChannelsControl actionStartCh actionPauseCh actionResetCh",
        "keyboard-shortcuts.html": "actionUserGuide",
        "neuron-lab.html": "neuronLabCopy",
    },
    LAB: {
        "neuron-lab.html": "run pause step stop repeatArticle articleReference matlab pinReference",
        "neuron-lab.html#series": "configureLane configureSeries startSeries continueSeries repeatPoint",
    },
    TRAIN: {
        "training.html#catalog": "trainingHomeAction openProject openArchive currentProject research",
        "training.html#files": "openProjectAction openArchiveAction saveTraining exitTraining toDesigner",
        "training-controls.html#keys": "train repeat pause step stop verify undoRebuild report trainingKeys",
        "training-controls.html#navigation": "trainingHelp allGuides trainingContext datasetTab",
        "training-controls.html#more": "more",
        "training-data.html#rows": "addPattern datasetMenu",
        "training-data.html#spikes": "editPattern applyDelay",
        "training-history.html#steps": "stepStage stepAnswer freshStudy unlockExploration epochTrace",
        "training-history.html#control": "consoleStudy referencePanel",
        "training-results.html#threshold": "calibrate applyThreshold testSplit",
    },
}


def link_guides(root, pins, rows):
    pins["Bin"] = git(root, "rev-parse", pins["."] + ":Bin").decode().strip()
    links = [(window, name, topic) for window, groups in TOPICS.items()
             for topic, ids in groups.items() for name in ids.split()]
    unique(((w, k) for w, k, _ in links), "guide mapping")
    for win, key, topic in links:
        match = [r for r in rows if r["name"] == key and win in r["windows"]
                 and r["kind"] not in ("declaration", "shortcut")]
        require(len(match) == 1, "missing or ambiguous guide target: " + win + "/" + key)
        match[0]["guide_candidate"] = "Bin/Help/ru/" + topic
    for row in rows:
        if row["source"] == LAUNCHER and row.get("variable") == "chooser":
            row["guide_candidate"] = "Bin/Help/ru/index.html"
    for link in sorted({r["guide_candidate"] for r in rows if "guide_candidate" in r}):
        path, _, anchor = link.partition("#")
        html = git(root / "Bin", "show", pins["Bin"] + ":" + path[4:]).decode("utf-8-sig")
        check_content(html)
        anchors = re.findall(r'<(?:a|h[1-6])\b[^>]*\b(?:name|id)="([^"]+)"', html)
        require(not anchor or anchors.count(anchor) == 1, "missing or ambiguous anchor: " + link)


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def coverage(rows):
    unique((r["id"] for r in rows), "GUI source positions")
    check_content(json.dumps(rows, ensure_ascii=False))
    for row in rows:
        require(row["windows"] and set(row["windows"]) <= set(WINDOWS), "unknown window")
        require(row["kind"] in {"action", "button", "shortcut", "dynamic", "declaration"}, "unknown kind")
        if row["kind"] in ("action", "button"):
            require(row["label"], "caption missing")
        if row["kind"] == "shortcut":
            require(row["shortcut"], "shortcut missing")
    for win, names in {
        DESIGN: "actionLoadConfig actionSaveConfig actionStart actionPause actionStep actionReset actionRunNSteps",
        LAB: "run pause step stop startSeries repeatPoint",
        TRAIN: "train pause step stop verify report consoleStudy",
    }.items():
        required = set(names.split())
        found = [r["name"] for r in rows if win in r["windows"] and r["name"] in required
                 and r["kind"] in ("action", "button")]
        require(set(found) == required and len(found) == len(required), "missing or duplicate command in " + win)
    require(any(r["shortcut"] == "Ctrl+Shift+F12" and set(r["windows"]) == set(WINDOWS)
                for r in rows), "missing workspace chooser")
    return dict(Counter(r["kind"] for r in rows))


def build(root, revision=NMSDK):
    pins, files = snapshot(root, revision)
    rows = []
    skipped = Counter()
    for path, source in sorted(files.items()):
        if path.endswith(".ui"):
            rows.extend(form_entries(path, source))
        else:
            rows.extend(cpp_entries(path, source, skipped))
    link_guides(root, pins, rows)
    stats = coverage(rows)
    per_window = {}
    for win in WINDOWS:
        group = [r for r in rows if win in r["windows"]]
        per_window[win] = dict(sites=len(group), kinds=dict(Counter(r["kind"] for r in group)),
                               with_guide=sum("guide_candidate" in r for r in group))
    summary = dict(schema=1, publishable=False, revisions=pins, scanned_files=len(files),
                   files_with_sites=len({r["source"] for r in rows}), source_sha256=digest(files),
                   sites=len(rows), kinds=stats, windows=per_window, excluded=dict(skipped),
                   shared_sites=sum(len(r["windows"]) > 1 for r in rows),
                   with_guide=sum("guide_candidate" in r for r in rows), registry_sha256=digest(rows))
    return {"summary": summary, "sites": rows, "sources": sorted(files)}


def verify(report, expected):
    require(report["summary"] == expected, "GUI coverage differs from the checked source inventory")
    coverage(report["sites"])
    require(digest(report["sites"]) == expected["registry_sha256"], "GUI rows differ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--current", action="store_true", help="read HEAD with its submodule commits")
    parser.add_argument("--output", type=Path, help="new internal JSON outside the checkout")
    parser.add_argument("--check", type=Path, help="compare against a reviewed JSON summary")
    args = parser.parse_args()
    if args.output and args.output.resolve().is_relative_to(args.root.resolve()):
        parser.error("keep the detailed registry outside the checkout")
    try:
        report = build(args.root, "HEAD" if args.current else NMSDK)
        if args.check:
            expected = json.loads(args.check.read_bytes(), object_pairs_hook=json_object)
            verify(report, expected)
        if args.output:
            with args.output.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(report, out, ensure_ascii=False, indent=2)
                out.write("\n")
        print(json.dumps(report["summary"], ensure_ascii=False, indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError, subprocess.CalledProcessError) as err:
        print(f"Ошибка реестра команд интерфейса: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

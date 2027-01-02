"""Build the offline RU guide from the explicitly reviewed native help files."""
import argparse
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import struct

from inventory import HelpPage, check_content, json_object, require

ROOT = Path(__file__).resolve().parents[2]
# Add a page here only after inspecting both localizations. The desktop
# command inventory and draft research material are never globbed into this file.
GROUPS = (
    ("Начало работы", "index getting-started gui-start service-start keyboard-shortcuts settings-widget"),
    ("Проектирование", "designer configuration-wizard modern-diagram channels-widget class-editor test-creator"),
    ("Компоненты", "components classes-list-widget components-list-widget component-property-editor component-links-widget"),
    ("Наблюдение и диагностика", "watch-window graph-widget images-widget draw-engine-widget status-panel "
                               "logger-widget profiling-widget tcp-server-widget"),
    ("Расчёты и эксперименты", "neuron-lab portal-runs console"),
    ("Структурное обучение", "training training-data training-parameters training-protocols training-controls "
                             "training-plots training-results training-history"),
)
FIGURES = ("archive", "catalog", "initialStructure", "iterations", "recognition", "scale", "spikes",
           "steps", "structure", "threshold")
TAGS = frozenset("h1 h2 h3 p b strong div a ol ul li code img br hr table tr th td nav em kbd pre".split())
LINK = re.compile(r"([a-z0-9-]+)\.html(?:#([A-Za-z0-9_-]+))?")
IMAGE = re.compile(r"training/([a-zA-Z0-9_-]+)\.png")


def text_sha(file):
    return sha256(file.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


class Body(HTMLParser):
    """Emit document nodes, never raw markup or arbitrary source attributes."""
    def __init__(self, path, text):
        super().__init__()
        self.page = HelpPage("Help/ru/"+path, text)
        self.index = 0
        self.roots = []
        self.stack = []
        self.ended = False
        self.links, self.images = [], set()
        self.feed(text)
        self.close()
        require(self.ended and not self.stack and self.index == len(self.page.entries), f"Incomplete guide {path}")

    def append(self, value):
        self.stack[-1][2].append(value)

    def handle_starttag(self, tag, attrs):
        if tag == "body":
            require(not self.ended and not self.stack and not attrs, "Invalid body")
            self.stack.append(["body", "", self.roots])
            return
        if not self.stack:
            require(not self.ended and tag in ("html", "head", "title", "meta", "link"), "Unexpected document tag")
            return
        require(tag in TAGS and len(dict(attrs)) == len(attrs), f"Invalid guide node {tag}")
        attr = dict(attrs)
        meta = ""
        if tag in ("h1", "h2", "h3"):
            entry = self.page.entries[self.index]
            self.index += 1
            require(not attr and entry["level"] == int(tag[1]), "Heading mismatch")
            meta = entry["id"].rsplit(":", 1)[-1]
            require(re.fullmatch(r"[a-zA-Z0-9_-]+", meta), "Invalid heading anchor")
        elif tag == "a":
            if set(attr) == {"name"}:
                require(self.stack[-1][0] in ("h1", "h2", "h3") and
                        self.stack[-1][1] == attr["name"], "Misplaced anchor")
                tag_out = ["a", "", []]
                self.stack.append(tag_out)
                return
            require(set(attr) == {"href"}, "Expected a link")
            href = attr["href"]
            if IMAGE.fullmatch(href):
                name = IMAGE.fullmatch(href)[1]
                require(name in FIGURES, "Unknown image link")
                meta = "figure/"+name
            else:
                if href.startswith("#"):
                    href = self.page.path.split("/")[-1]+href
                require(LINK.fullmatch(href), "Expected a local manual link")
                target, section = LINK.fullmatch(href).groups()
                self.links.append((target, section))
                meta = target+("/"+section if section else "")
        elif tag == "img":
            require(set(attr) == {"src", "alt"} and attr["alt"].strip() and IMAGE.fullmatch(attr["src"]),
                    "Expected a captioned manual figure")
            image = IMAGE.fullmatch(attr["src"])[1]
            require(image in FIGURES, "Unknown manual figure")
            self.images.add(image)
            meta = [image, attr["alt"]]
        elif tag == "pre":
            require(attr in ({}, {"class": "sh"}), "Unexpected code attributes")
        elif tag == "div":
            require(set(attr) == {"class"} and attr["class"] in ("divider", "info", "warning"), "Unknown callout")
            meta = attr["class"]
        else:
            require(not attr, "Unexpected guide attributes")
        item = [tag, meta, []]
        self.append(item)
        if tag not in ("br", "img", "hr"):
            self.stack.append(item)

    def handle_endtag(self, tag):
        if not self.stack:
            require(tag in ("head", "title", "html"), "Unexpected closing tag")
            return
        name, meta, nodes = self.stack.pop()
        require(tag == name, f"Unbalanced {tag} in {self.page.path}")
        if tag == "a" and not meta:
            require(not nodes, "Anchor text would be lost")
        if tag == "body":
            self.ended = True

    def handle_data(self, data):
        if self.stack:
            if self.stack[-1][0] == "pre":
                self.append(data)
            elif data.strip():
                self.append(re.sub(r"\s+", " ", data))
            elif data and self.stack[-1][0] not in ("body", "ul", "ol", "table", "tr", "nav"):
                self.append(" ")


def compile_guide(root=ROOT):
    source = root/"Bin/Help/ru"
    result = dict(version=1, language="ru", groups=[], pages={}, figures={})
    pages = result["pages"]
    links, images = [], set()
    for title, keys in GROUPS:
        result["groups"].append(dict(title=title, pages=keys.split()))
        for key in keys.split():
            require(key not in pages, "Repeated manual page")
            filename = key+".html"
            file = source/filename
            require(file.is_file() and not file.is_symlink() and file.resolve().parent == source.resolve(),
                    "Missing manual source")
            body = Body(filename, file.read_text(encoding="utf-8-sig"))
            require(len({e["anchor"] for e in body.page.entries if e["anchor"]}) == len(body.page.anchors),
                    "Missing manual anchor")
            pages[key] = dict(title=body.page.entries[0]["title"], sourceSha256=text_sha(file),
                              entries=[dict(id=e["id"].rsplit(":", 1)[-1], title=e["title"], level=e["level"])
                                       for e in body.page.entries], nodes=body.roots)
            links.extend(body.links)
            images.update(body.images)
    for target, section in links:
        require(target in pages and (not section or any(e["id"] == section for e in pages[target]["entries"])),
                f"Unknown guide target {target}/{section}")
    require(images == set(FIGURES), "Missing illustrations")
    for image in FIGURES:
        file = source/"training"/(image+".png")
        require(file.is_file() and not file.is_symlink() and file.resolve().parent == source.resolve()/"training",
                "Missing local illustration")
        data = file.read_bytes()
        require(data.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR") and len(data) < 1024*1024,
                "Invalid manual image")
        width, height = struct.unpack_from(">II", data, 16)
        require(0 < width <= 4096 and 0 < height <= 4096, "Invalid image size")
        result["figures"][image] = dict(width=width, height=height, sha256=sha256(data).hexdigest())
    keys = json.loads((source.parent/"console-keys.json").read_bytes(), object_pairs_hook=json_object)
    prefix = "console.html#"
    require(isinstance(keys, dict) and len(keys) == 34 and all(re.fullmatch(r"-{1,2}[a-zA-Z0-9?-]+", k) and
            isinstance(v, str) and v.startswith(prefix) and v.removeprefix(prefix) in {e["id"] for e in pages["console"]["entries"]}
            for k, v in keys.items()), "Invalid console switch")
    result["switches"] = {k: v.removeprefix(prefix) for k, v in keys.items()}
    result["guiSwitches"] = {key: anchor for anchor, group in (
        ("info", "--help -h -? --help-all"), ("scenario", "--scenario --select-scenario"),
        ("project", "--config -c"), ("run", "--calc-time -t --start-calc -s --exit-after-calc -x"),
        ("watch", "--watch-debug"),
    ) for key in group.split()}
    require(set(result["guiSwitches"].values()) <= {e["id"] for e in pages["gui-start"]["entries"]},
            "Invalid desktop option target")
    service = {}
    for anchor, group in (
        ("info", "--help -h -? --help-all"), ("portal", "--port --data-dir --workspace"),
        ("dispatcher", "--workspace --console --fig5 --data-dir"), ("optional", "--gui --iris2022"),
        ("compute", "--config --workspace --console --fig5"), ("servers", "--servers"),
    ):
        require(anchor in {e["id"] for e in pages["service-start"]["entries"]}, "Invalid service option target")
        for key in group.split():
            service.setdefault(key, []).append(anchor)
    result["serviceSwitches"] = service
    # Content is text and typed nodes only. Check it again after entity decoding.
    text = json.dumps(result, ensure_ascii=False, separators=(",", ":"))+"\n"
    check_content(text)
    qrc = ['<RCC>', '  <qresource prefix="/guide">']
    for name in FIGURES:
        qrc.append(f'    <file alias="{name}.png">../../Bin/Help/ru/training/{name}.png</file>')
    return result, text, "\n".join(qrc + ['  </qresource>', '</RCC>', ''])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Update the reviewed guide resources")
    args = parser.parse_args()
    guide, text, images = compile_guide()
    directory = ROOT/"App/ResearchPortal"
    for path, content in ((directory/"web/guide.json", text), (directory/"Guide.qrc", images)):
        if args.write:
            path.write_text(content, encoding="utf-8", newline="\n")
        require(path.read_text(encoding="utf-8") == content, f"Guide differs from source: {path.name}")
    print(len(guide["pages"]), "pages", sum(len(p["entries"]) for p in guide["pages"].values()),
          "sections", len(guide["figures"]), "figures")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))

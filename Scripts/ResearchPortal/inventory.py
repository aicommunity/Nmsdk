"""Internal source inventory for stage 02. Read a committed snapshot, never working files."""
import argparse
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
import io
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import sys
from urllib.parse import parse_qs, unquote, urlsplit

NMSDK = "82e3b681dfa4e1d2bab7af6d856df8d33d6b8011"
BIN = "4bc107c46bc7ecf49db10dfe73519f011d32b0d0"
CATALOGS = {
    "neuron": ("Configs/NeuronLab/catalog.json", "Configs/SpikeSamples/NM-Neurons/", 2),
    "structural": ("Configs/StructuralTraining/Catalog/catalog.json", "Configs/", 1),
}
# A stop signal for review, never a classification of material as public.
RESTRICTED = re.compile(
    r"time[\s_‐‑–—-]*(?:learn|train|обуч)|develop_uni|не\s*опублик|"
    r"не\s*публиковать|закрыт\w*\s+(?:материал|работ|раздел|стать)|"
    r"\b(?:unpublished|private|internal|confidential|restricted|draft|embargo|closed)\b|"
    r'["\'](?:published|public)["\']\s*:\s*false|[?&]id=34(?:\D|$)', re.I)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_content(text):
    require(not RESTRICTED.search(unquote(unescape(text))),
            "Обнаружен признак закрытого материала. Нужна ручная проверка.")


def git(repo, *args, data=None):
    return subprocess.check_output(["git", "-C", str(repo), *args], input=data)


def snapshot(root, revision=NMSDK):
    commit = git(root, "rev-parse", "--verify", revision + "^{commit}").strip().decode()
    bin_commit = git(root, "rev-parse", commit + ":Bin").strip().decode()
    require(commit != NMSDK or bin_commit == BIN,
            "Неверная ревизия подмодуля Bin")
    repo = root / "Bin"
    files = set(git(repo, "ls-tree", "-r", "-z", "--name-only", bin_commit).decode().split("\0"))
    files.discard("")
    names = sorted(f for f in files if f.startswith("Help/ru/") and f.endswith(".html"))
    names += [source[0] for source in CATALOGS.values()]
    request = "".join(f"{bin_commit}:{f}\n" for f in names).encode()
    stream = io.BytesIO(git(repo, "cat-file", "--batch", data=request))
    texts = {}
    for name in names:
        header = stream.readline().split()
        require(len(header) == 3 and header[1] == b"blob", "Не найден файл " + name)
        texts[name] = stream.read(int(header[2])).decode("utf-8-sig")
        require(stream.read(1) == b"\n", "Оборвана выдача Git")
    return texts, files, commit, bin_commit


def unique(values, context):
    values = list(values)
    require(len(values) == len(set(values)), "Повтор в " + context)


def json_object(pairs):
    unique((k for k, _ in pairs), "ключах JSON")
    return dict(pairs)


def web_link(url):
    p = urlsplit(url)
    require(p.scheme == "https" and p.hostname and p.path and not re.search(r"\s", url),
            "Неверная внешняя ссылка")
    if p.hostname == "neuromodeler.ru":
        ids = parse_qs(p.query).get("id", [])
        require(len(ids) == 1 and ids[0].isdigit() and int(ids[0]) != 34,
                "Требуется сверка страницы сайта")
        return "site:" + ids[0]
    return None


class HelpPage(HTMLParser):
    def __init__(self, path, text):
        super().__init__()
        self.path = path
        self.links, self.anchors, self.entries, self.parents = [], [], [], []
        self.tag = None
        check_content(text)
        self.feed(text)
        self.close()
        require(self.tag is None and self.entries and self.entries[0]["level"] == 1,
                "Нет основного заголовка в " + path)
        unique(self.anchors, path + " (якоря)")
        unique((item["id"] for item in self.entries), path + " (разделы)")

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        for key in ("href", "src"):
            if key in values:
                require(values[key], "Пустая ссылка в " + self.path)
                self.links.append(values[key])
        if tag in ("h1", "h2", "h3"):
            require(not self.tag, "Вложенный заголовок в " + self.path)
            self.tag, self.words, self.anchor = tag, [], None
        anchor = values.get("id") or (tag == "a" and values.get("name"))
        if anchor:
            self.anchors.append(anchor)
            if self.tag:
                self.anchor = anchor

    def handle_data(self, data):
        if self.tag:
            self.words.append(data)

    def handle_endtag(self, tag):
        if tag != self.tag:
            return
        level = int(tag[1])
        title = " ".join("".join(self.words).split())
        require(title and level <= len(self.parents) + 1 and (level > 1 or not self.entries),
                "Неверная иерархия заголовков в " + self.path)
        self.parents[level-1:] = [title]
        # An unanchored heading is a candidate, not an invented browser fragment.
        token = self.anchor or sha256("\n".join(self.parents).encode()).hexdigest()[:16]
        page_id = self.path.removeprefix("Help/ru/").removesuffix(".html")
        self.entries.append({"id": "help:" + page_id + ":" + token, "level": level,
                             "title": title, "anchor": self.anchor})
        self.tag = None


def help_inventory(texts, files):
    pages = {f: HelpPage(f, body) for f, body in sorted(texts.items()) if f.endswith(".html")}
    require("Help/ru/index.html" in pages, "Нет содержания справки")
    for path, page in pages.items():
        for link in page.links:
            p = urlsplit(link)
            if p.scheme or p.netloc:
                web_link(link)
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(p.path))) if p.path else path
            require(target in files and target.startswith("Help/"), "Неверный путь в " + path)
            if p.fragment:
                require(target in pages and unquote(p.fragment) in pages[target].anchors,
                        "Не найден якорь из " + path)
    return [{"path": p.path, "headings": p.entries, "links_checked": len(p.links)}
            for p in pages.values()]


def catalog(key, text, files):
    source, prefix, version = CATALOGS[key]
    data = json.loads(text, object_pairs_hook=json_object)
    check_content(json.dumps(data, ensure_ascii=False))
    require(data["version"] == version, "Неизвестная версия " + source)
    pub, topics, variants = data["publications"], data["articles"], data["projects"]
    for rows, field in ((pub, "id"), (topics, "id"), (variants, "name")):
        require(rows and all(r[field].strip() and r["title"].strip() for r in rows),
                "Отсутствуют записи, коды или названия в " + source)
        unique((r[field].casefold() for r in rows), source + " (" + field + ")")
    unique((" ".join(p["title"].casefold().split()) for p in pub), source + " (публикации)")
    unique((v["number"] for v in variants), source + " (номера)")
    unique(data["sections"], source + " (группы)")
    topic_ids = {t["id"] for t in topics}
    result = {"source": source, "publications": [], "topics": [], "variants": []}
    target_topics = set()
    for p in pub:
        refs = p["experiments"]
        require(refs and refs.keys() <= topic_ids, "Неизвестная тема публикации " + p["id"])
        target_topics.update(refs)
        site = web_link(p["url"])
        doi = p["url"].removeprefix("https://doi.org/") if p["url"].startswith("https://doi.org/") else None
        require(not p.get("doi") or p["doi"] == doi, "Расхождение DOI у " + p["id"])
        result["publications"].append({"id": key + ":publication:" + p["id"], "title": p["title"],
            "url": p["url"], "site_id": site, "doi": doi,
            "topics": {key + ":topic:" + t: label for t, label in refs.items()}})
    forward, reverse = [], []
    for t in topics:
        require(t["models"], "Тема без вариантов " + t["id"])
        require(0 <= t["group"] < len(data["sections"]), "Неизвестная группа " + t["id"])
        site = web_link(t["url"]) if "url" in t else None
        if key == "neuron":
            require(site == "site:" + t["id"], "Страница не соответствует теме " + t["id"])
        forward.extend((t["id"], name) for name in t["models"])
        result["topics"].append({"id": key + ":topic:" + t["id"], "title": t["title"],
            "section": data["sections"][t["group"]], "site_id": site, "url": t.get("url"),
            "variants": [key + ":variant:" + name for name in t["models"]]})
    for v in variants:
        path = prefix + v["path"]
        require(path in files, "Отсутствует проект " + v["name"])
        for asset in v.get("files", {}):
            require(str(PurePosixPath(path).parent / asset) in files,
                    "Отсутствует файл проекта " + v["name"])
        reverse.extend((t, v["name"]) for t in v["topics"])
        result["variants"].append({"id": key + ":variant:" + v["name"], "title": v["title"],
                                   "project": path})
    unique(forward, source + " (варианты темы)")
    unique(reverse, source + " (темы варианта)")
    require(set(forward) == set(reverse), "Не совпадают связи тем и вариантов в " + source)
    result["topics_without_publication"] = sorted(key + ":topic:" + t for t in topic_ids - target_topics)
    result["variants_without_topic"] = [key + ":variant:" + v["name"] for v in variants if not v["topics"]]
    return result


def build(root, revision=NMSDK):
    texts, files, commit, bin_commit = snapshot(root, revision)
    help_pages = help_inventory(texts, files)
    labs = {key: catalog(key, texts[src], files) for key, (src, _, _) in CATALOGS.items()}
    unique((p["doi"].casefold() for c in labs.values() for p in c["publications"] if p["doi"]), "DOI")
    totals = {k: sum(len(c[k]) for c in labs.values()) for k in
              ("publications", "topics", "variants", "topics_without_publication", "variants_without_topic")}
    totals.update(help_pages=len(help_pages), help_sections=sum(len(p["headings"]) - 1 for p in help_pages),
                  help_links=sum(p["links_checked"] for p in help_pages),
                  projects=len({v["project"] for c in labs.values() for v in c["variants"]}))
    return {"schema": 1, "publishable": False, "nmsdk": commit, "bin": bin_commit,
            "totals": totals, "help": help_pages, "catalogs": labs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Nmsdk repository with Bin")
    parser.add_argument("--current", action="store_true", help="use HEAD and the Bin gitlink in HEAD")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--output", type=Path, help="write a new internal JSON report")
    mode.add_argument("--check", type=Path, help="compare with a saved report")
    args = parser.parse_args()
    if args.output and args.output.resolve().is_relative_to(args.root.resolve()):
        parser.error("keep the unfiltered registry outside the checkout")
    try:
        report = build(args.root, "HEAD" if args.current else NMSDK)
        blob = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        if args.check:
            require(args.check.read_text(encoding="utf-8") == blob, "Реестр отличается от контрольного")
        elif args.output:
            with args.output.open("x", encoding="utf-8", newline="\n") as out:
                out.write(blob)
        print(json.dumps(report["totals"], sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.CalledProcessError) as err:
        print(f"Ошибка инвентаризации: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

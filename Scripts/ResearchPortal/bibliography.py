"""Link a reviewed WebDev bibliography export to the internal SDK catalogs."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit

from inventory import build, check_content, require, unique

BIBLIOGRAPHY = "https://neuromodeler.ru/index.php?option=com_content&view=article&id=44&lang=ru&Itemid=677"


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = {}
        self.current = None
        self.depth = 0
        self.related = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "li":
            if self.depth:
                self.depth += 1
            elif re.fullmatch(r"ref[1-9]\d*", attrs.get("id", "")):
                number = int(attrs["id"][3:])
                require(number not in self.rows, "duplicate bibliography number")
                self.current = self.rows[number] = {"text": [], "doi": [], "related": []}
                self.depth = 1
        if not self.depth:
            return
        if tag == "details":
            self.related = True
        if tag == "a":
            href = attrs.get("href", "")
            parsed = urlsplit(href)
            if self.related:
                require(parsed.hostname in (None, "neuromodeler.ru"), "unknown research link")
                article, = parse_qs(parsed.query).get("id", [])
                require(article.isdigit() and article != "34", "unavailable website article")
                self.current["related"].append(int(article))
            elif parsed.hostname == "doi.org":
                self.current["doi"].append(parsed.path.strip("/").casefold())

    def handle_data(self, data):
        if self.depth and not self.related:
            self.current["text"].append(data)

    def handle_endtag(self, tag):
        if tag == "details":
            self.related = False
        if tag == "li" and self.depth:
            self.depth -= 1
            if not self.depth:
                self.current = None


def normalize(title):
    return "".join(c for c in title.casefold() if c.isalnum())


def match(articles, inventory):
    parser = References()
    html = articles["44"]["introtext"]
    parser.feed(html)
    parser.close()
    require(not parser.depth and parser.rows, "incomplete bibliography")
    records, used = [], set()
    publications = [item for catalog in inventory["catalogs"].values() for item in catalog["publications"]]
    for number, row in sorted(parser.rows.items()):
        text = " ".join(" ".join(row["text"]).split())
        require(text, f"empty bibliography entry {number}")
        check_content(text)
        unique(row["related"], f"ref{number}")
        for page in row["related"]:
            require(str(page) in articles, f"missing web article {page}")
            check_content(articles[str(page)]["title"])
        found = []
        for publication in publications:
            doi = (publication["doi"] or "").casefold()
            title = normalize(publication["title"])
            title_match = title and title in normalize(text)
            if doi and row["doi"]:
                require(not title_match or doi in row["doi"], f"title/DOI conflict at ref{number}")
                if doi in row["doi"]:
                    found.append((publication["id"], "doi"))
            elif title_match:
                found.append((publication["id"], "title"))
        require(len(found) <= 1, f"ambiguous bibliography match {number}")
        code, method = found[0] if found else (None, None)
        require(not code or code not in used, f"ambiguous SDK match {code}")
        if code:
            used.add(code)
        records.append(dict(reference=number, citation=text, catalog=code, matched_by=method,
                            related_articles=row["related"]))
    missing = [p["id"] for p in publications if p["id"] not in used]
    return dict(schema=1, publishable=False, bibliography=BIBLIOGRAPHY,
                bibliography_html_sha256=hashlib.sha256(html.encode("utf-8")).hexdigest(),
                records=records, unmatched_catalog_ids=missing,
                totals=dict(references=len(records), linked_catalogs=len(used),
                            with_research_links=sum(bool(r["related_articles"]) for r in records),
                            research_links=sum(len(r["related_articles"]) for r in records)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("articles", type=Path, help="reviewed WebDev build/articles.json")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--output", type=Path)
    action.add_argument("--check", type=Path)
    args = parser.parse_args()
    result = match(json.loads(args.articles.read_bytes()), build(args.root))
    if args.check:
        require(json.loads(args.check.read_bytes()) == result, "bibliography no longer matches")
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
            f.write("\n")
    print(json.dumps(result["totals"], sort_keys=True))
    if result["unmatched_catalog_ids"]:
        raise SystemExit(f"unmatched catalog records: {result['unmatched_catalog_ids']}")


if __name__ == "__main__":
    main()

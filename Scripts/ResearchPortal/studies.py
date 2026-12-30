"""Verify the curated study register against the pinned source tree, without running a model."""
import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

from inventory import NMSDK, build, check_content, git, json_object, require, unique


def sources(root, paths):
    names = sorted(paths)
    request = "".join(f"{NMSDK}:{name}\n" for name in names).encode()
    stream = io.BytesIO(git(root, "cat-file", "--batch", data=request))
    for name in names:
        header = stream.readline().split()
        require(len(header) == 3 and header[1] == b"blob", "Нет файла в опорной версии " + name)
        size = int(header[2])
        body = stream.read(size)
        require(size == len(body) and stream.read(1) == b"\n", "Оборвана выдача Git")
        text = body.decode("utf-8-sig")
        check_content(text)
        if name.endswith(".md"):
            require(text.strip().startswith("#"), "Отсутствует описание эксперимента " + name)
        elif name.endswith(".csv"):
            rows = csv.reader(io.StringIO(text))
            fields = next(rows, [])
            require(len(fields) > 1 and len(next(rows, [])) == len(fields), "Нет таблицы " + name)
        else:
            data = json.loads(text, object_pairs_hook=json_object)
            require(isinstance(data, dict) and any(isinstance(v, list) and v for v in data.values()),
                    "Нет серии наблюдений " + name)
    require(not stream.read(), "Неверное число ответов Git")


def validate(root, data):
    check_content(json.dumps(data, ensure_ascii=False))
    require(set(data) == {"schema", "nmsdk", "publishable", "reserved", "scope", "status", "studies"}
            and data["schema"] == 1 and data["nmsdk"] == NMSDK
            and data["publishable"] is False and data["reserved"] is True,
            "Неверная версия, отметка резерва или режим выпуска")
    rows = data["studies"]
    require(isinstance(rows, list) and rows, "Нет исследовательских серий")
    unique((r["id"] for r in rows), "кодах серий")
    unique((r["question"].strip().casefold() for r in rows), "вопросах")
    unique(((r["method"], tuple(sorted(r["data"]))) for r in rows), "наборах источников")
    paths = set()
    for row in rows:
        require(set(row) == {"id", "kind", "title", "question", "check", "limit",
                             "method", "data", "catalog_topic", "article_context"},
                "Неверные поля серии")
        require(re.fullmatch(r"study:[0-9]{2,}", row["id"])
                and row["kind"] in {"model", "numerical", "historical", "measurement"}
                and all(isinstance(row[k], str) and row[k].strip() for k in ("title", "check", "limit"))
                and row["question"].endswith("?"), "Неполная карточка " + row["id"])
        require(row["method"].endswith(".md") and isinstance(row["data"], list) and row["data"]
                and all(path.endswith((".csv", ".json")) for path in row["data"]),
                "Нужны методика и данные " + row["id"])
        unique(row["data"], row["id"])
        for path in [row["method"], *row["data"]]:
            p = PurePosixPath(path)
            require(path.startswith(("Docs/Audit/", "Docs/GUI/", "Reports/")) and str(p) == path
                    and ".." not in p.parts and not re.search(r"[\\:\x00-\x1f]", path),
                    "Недопустимый путь " + row["id"])
            paths.add(path)
    catalogs = build(root)["catalogs"].values()
    articles = {a["id"] for c in catalogs for a in c["publications"]}
    independent = {t for c in catalogs for t in c["topics_without_publication"]}
    linked = {r["catalog_topic"] for r in rows if r["catalog_topic"] is not None}
    require(linked == independent, "Расхождение с темами без привязки к публикации")
    require(all(r["article_context"] is None or r["article_context"] in articles for r in rows),
            "Неизвестный контекст статьи")
    sources(root, paths)
    return {"studies": len(rows), "sources": len(paths), "topics_without_publication": len(linked),
            "with_article_context": sum(r["article_context"] is not None for r in rows),
            "kinds": dict(Counter(r["kind"] for r in rows))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--file", type=Path)
    args = parser.parse_args()
    path = args.file or args.root / "Docs/ResearchPortal/Studies.json"
    try:
        data = json.loads(path.read_bytes(), object_pairs_hook=json_object)
        print(json.dumps(validate(args.root, data), sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, AttributeError, csv.Error,
            subprocess.CalledProcessError) as error:
        print(f"Ошибка реестра исследований: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

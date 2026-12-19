"""Cross-check the original Learner workbook independently of the console runs."""

import json
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from check import base, sha
from cold_panel import out, pattern
from train_prediction import peak

folder = Path("Docs/ClassicStructTrainExperiments/Эксперименты/Тестирование")
book = folder / "Протоколы экспериментов.xlsx"
title = "Корректность обучения с нуля"


study = folder.parent / "Исследование/Обучение нескольким примерам.xlsx"
study_title = "Исследование примеров"


def original_sheet(book, title):
    """Read the recorded numbers (including cached formula values), never edit the workbook."""
    with ZipFile(book) as z:
        sheets = ET.fromstring(z.read("xl/workbook.xml")).findall(".//{*}sheet")
        sel = next(e for e in sheets if e.get("name") == title)
        link = sel.get(
            "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        )
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        part = next(r.get("Target") for r in rels if r.get("Id") == link)
        if not part.startswith("/"):
            part = "xl/" + part
        doc = ET.fromstring(z.read(part.lstrip("/")))
        return {
            c.get("r"): c.findtext("{*}v")
            for c in doc.findall(".//{*}c")
            if c.get("t", "n") == "n"
        }


def series():
    v = sheet()
    raw = json.loads((base / "reference.json").read_text("utf-8-sig"))
    result = []
    for r in raw["archive"]["cold"]:
        if r["kind"] != "learner":
            continue
        key = str(r["id"])
        assert r["source"]["sheet"] == title
        row = str(r["source"]["row"])

        def values(cols, row=row):
            return [float(v[c + row]) for c in cols.split()]

        assert int(v["J" + row]) == r["id"]
        assert values("K L M N O") == r["pattern"]
        # The first delay in row 43 is printed with fewer digits.
        assert (
            max(
                abs(u - base_delay) for u, base_delay in zip(r["pattern"], pattern(key))
            )
            < 1e-16
        )
        assert values("U V W X Y") == r["dendrites"]
        assert values("AF AG AH AI AJ") == r["synapses"]
        assert values("BG BH BI") == [
            r[t] for t in ("iterations", "dendrite_iterations", "synapse_iterations")
        ]
        result.append(
            {
                "key": key,
                "pattern": r["pattern"],
                "row": int(row),
                "repeat": r["repeat"],
                "case": r["case"],
                "D": r["dendrites"],
                "S": r["synapses"],
                "N": r["iterations"],
                "Nd": r["dendrite_iterations"],
                "Ns": r["synapse_iterations"],
                "target": values("AL AM AN AO AP"),
                "difference": values("AQ AR AS AT AU"),
                "dt_s": values("AV AW AX AY AZ"),
            }
        )
    assert len(result) == 30 and Counter(r["repeat"] for r in result) == {
        1: 10,
        2: 10,
        3: 10,
    }
    assert sorted(r["row"] for r in result) == [
        i + 18 * j for j in range(3) for i in range(5, 15)
    ]
    return result


def origin_samples():
    return np.unique(
        np.concatenate(
            [
                np.arange(
                    max(0, (2**i) * 2000 - 650), (2**i) * 2000 + 250, dtype=np.int64
                )
                for i in range(10)
            ]
            + [np.arange(2000)]
        )
    )


def clocks(ref, rounded):
    """Test existence, NOT historical identification. Search 125 ms of ticks
    near each binary exponent boundary. At fixed exponents, shifting both
    timestamps by 1/8 s preserves the exact binary rounding pattern.
    """
    t = origin_samples()
    x = ref["pattern"]
    delays = [
        0.1 + (np.floor(tau * 10000 + 0.5) / 10000 if rounded else tau) for tau in x
    ]

    def tpeak(i):
        d, s = ref["D"][i], ref["S"][i]
        u = delays[i]
        h = int(u * 2000)
        first = h + (((t + h) / 2000.0 - t / 2000.0) < u).astype(int)
        return first + d + peak(d, s)[0]

    cal = tpeak(4)
    valid = np.ones(len(t), dtype=bool)
    for i in range(4):
        valid &= (cal - tpeak(i)) == round(ref["dt_s"][i] * 2000)
    return int(t[valid][0]) if valid.any() else None


def extra():
    """Row 4 averages two structures. Row 5 is the *trained* mean input."""
    values = sheet(study, study_title)
    data = []
    for key, num in [("51", 2), ("61", 3), ("mean", 5)]:

        def read(cols, tp, num=num):
            return [tp(values[c + str(num)]) for c in cols]

        x = read("IJKLM", float)
        assert x == pattern(key)
        data.append(
            {
                "key": key,
                "row": num,
                "pattern": x,
                "repeat": None,
                "case": study_title,
                "D": read("NOPQR", int),
                "S": read("STUVW", int),
            }
        )
    return data


# The complete working papers are local to the original research checkout.
# Keep the actual recorded numbers independent of this campaign's results.
draft = folder.parent / "Инофрмация о длинах дендритов и числе синапсов.xlsx"
draft_title = "Дендриты и синапсы"
snapshot = out / "sources.json"


def freeze():
    from author_data import author

    specs = [
        (
            book,
            title,
            [i + 18 * j for j in range(3) for i in range(5, 15)],
            [
                "J",
                "K",
                "L",
                "M",
                "N",
                "O",
                "U",
                "V",
                "W",
                "X",
                "Y",
                "AF",
                "AG",
                "AH",
                "AI",
                "AJ",
                "AL",
                "AM",
                "AN",
                "AO",
                "AP",
                "AQ",
                "AR",
                "AS",
                "AT",
                "AU",
                "AV",
                "AW",
                "AX",
                "AY",
                "AZ",
                "BG",
                "BH",
                "BI",
            ],
        ),
        (study, study_title, [2, 3, 5], list("IJKLMNOPQRSTUVW")),
        (draft, draft_title, range(2, 152), list("ABCDEFLMNOPW")),
    ]
    saved = {}
    for file, name, ids, cols in specs:
        orig = original_sheet(file, name)
        cells = {
            addr: orig[addr]
            for row in ids
            for col in cols
            if orig.get(addr := col + str(row)) is not None
        }
        saved[file.as_posix()] = {"sheet": name, "sha256": sha(file), "cells": cells}
    phases = list(author())
    saved["sequential"] = [{k: phases[i][k] for k in ("D", "S")} for i in (0, -1)]
    out.mkdir(parents=True, exist_ok=True)
    snapshot.write_bytes(
        (json.dumps(saved, ensure_ascii=False, indent=1) + "\n").encode()
    )


def recorded():
    return json.loads(snapshot.read_bytes())


def source_sha(file):
    digest = recorded()[file.as_posix()]["sha256"]
    if file.exists():
        assert sha(file) == digest, f"Source changed: {file}"
    return digest


def sheet(book=book, title=title):
    item = recorded()[book.as_posix()]
    assert item["sheet"] == title
    if book.is_file():
        source_sha(book)
        values = original_sheet(book, title)
        assert all(values[key] == x for key, x in item["cells"].items())
        return values
    return item["cells"]


if __name__ == "__main__":
    freeze()

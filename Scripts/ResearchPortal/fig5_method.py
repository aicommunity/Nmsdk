"""Independent developer check for the Fig5 teaching material. Python standard library only."""
import argparse
from hashlib import sha256
from html.parser import HTMLParser
import json
import math
from pathlib import Path
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zlib

PROJECT = "Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5"
REFERENCE = "Bin/Configs/NeuronLab/References"
NPZ = "Docs/Audit/Neuron-Models-Comparison/Reference-Neuron/Signals/Fig5.npz"
ARTICLE = "https://andjournal.sgu.ru/ru/node/6012"
DOI = "https://doi.org/10.18500/0869-6632-2022-30-3-299-310"
NAMES = ("CSNM", "IaF")
COLUMNS = ["t0", "t1", *(f"{name}.Output[{i}]" for name in NAMES for i in range(3)), "PGenerator.Output"]
HZ, COUNT = 8000, 3200


def require(ok, message):
    if not ok:
        raise ValueError(message)


def configuration(ini, model, parameters):
    # The project format has a numeric tag that is not an XML element name.
    project = ET.fromstring(ini.replace("<00>", "<channel>").replace("</00>", "</channel>"))
    channels = project.findall("Channels/*")
    require(len(channels) == 1 and project.findtext("General/ProjectName") == "Fig5", "Проект Fig5")
    for field, value in {"ModelFileName": "Model_00.xml", "ParametersFileName": "Parameters_00.xml",
                         "DefaultTimeStep": "8000", "GlobalTimeStep": "8000", "ResetAfterLoadFlag": "1"}.items():
        require(channels[0].findtext(field) == value, "Параметр проекта " + field)
    expected = {"PGenerator": dict(Delay=.1, Frequency=5, Amplitude=1, PulseLength=.001),
                "CSNM": dict(Ns=1, Nd=0, Nsyn=1, Mode=3, Gain=.3),
                "IaF": dict(Ns=1, Nd=0, Nsyn=1, Mode=2, Gain=1)}
    for text in (model, parameters):
        doc = ET.fromstring(text)
        for key, fields in expected.items():
            items = doc.findall("Model/Components/" + key)
            klass = "NPGenerator" if key == "PGenerator" else "NArticleNeuron"
            require(len(items) == 1 and items[0].get("Class") == klass, "Компонент " + key)
            for field, value in fields.items():
                values = items[0].findall("Parameters/" + field)
                require(len(values) == 1 and float(values[0].text) == value, key + "." + field)
    links = ET.fromstring(model).findall("Model/Links/elem")
    for key in NAMES:
        incoming = [link.find("Item") for link in links for end in link.findall("Connector")
                    if end.text == key and end.get("Name") == "Input"]
        require(len(incoming) == 1 and incoming[0] is not None and incoming[0].text == "PGenerator"
                and incoming[0].get("Name") == "Output", "Отсутствует общий стимул у " + key)


def peak(rows, column):
    # Compare integer end-of-tick times. Avoid exclusion of a bound due to float rounding.
    window = [i for i in range(len(rows)) if 105 * HZ <= (i + 1) * 1000 <= 200 * HZ]
    require(len(window) == 761, "Обе границы измерительного окна должны быть включены")
    highest = max(rows[i][column] for i in window)
    index = next(i for i in window if rows[i][column] == highest)
    return dict(index=index, end_ms=(index + 1) * 1000 / HZ, value=highest)


def analyse(rows):
    require(len(rows) == COUNT, "Требуется полная запись 400 мс")
    for i, row in enumerate(rows):
        require(len(row) == len(COLUMNS) and all(map(math.isfinite, row)), f"Повреждён отсчёт {i}")
        require(abs(row[0] - i / HZ) < 1e-14 and abs(row[1] - (i+1) / HZ) < 1e-14,
                f"Неверные границы такта {i}")
        require(row[8] == int(800 <= i < 808 or 2400 <= i < 2408), f"Изменён вход на такте {i}")
    result = {key: peak(rows, COLUMNS.index(key + ".Output[0]")) for key in NAMES}
    for key, idx, level in (("CSNM", 913, -.06338), ("IaF", 924, -.06524)):
        require(result[key]["index"] == idx and round(result[key]["value"], 5) == level,
                "Максимум не совпал с контрольным ориентиром " + key)
    result["delta_IaF_minus_CSNM_ms"] = result["IaF"]["end_ms"] - result["CSNM"]["end_ms"]
    return result


def sources(root):
    folder, ref = root / PROJECT, root / REFERENCE
    configuration(*[(folder / f).read_text(encoding="utf-8-sig")
                    for f in ("project.ini", "Model_00.xml", "Parameters_00.xml")])
    guide = (folder / "README.md").read_text(encoding="utf-8-sig")
    require(ARTICLE in guide and "безразмер" in guide and all(x in guide for x in ("-0,06524", "-0,06338")),
            "Проверьте описание Fig5, единицы и контрольные ориентиры")
    catalog = json.loads((root / "Bin/Configs/NeuronLab/catalog.json").read_bytes())
    paper, = (p for p in catalog["publications"] if p["id"] == "2022")
    lesson, = (p for p in catalog["articles"] if p["id"] == "72")
    require(paper["url"] == DOI and paper["experiments"]["72"] == "Рис. 5" and "Fig5" in lesson["models"],
            "Проверьте связь статьи с разбором рисунка 5")
    check = json.loads((root / "Docs/ResearchPortal/SourceCheck.json").read_bytes())
    require(check["status"] == "passed" and check["fig5"]["rows"] == COUNT and check["fig5"]["columns"] == 9,
            "Нет подтверждения первоисточника Fig5")
    meta = json.loads((ref / "Fig5.json").read_bytes())
    require(meta["columns"] == COLUMNS and meta["rows"] == COUNT and meta["hz"] == HZ
            and meta["kind"] == "archive" and meta["version"] == 1, "Неверная схема архива")
    data = (ref / "Fig5.dat").read_bytes()
    npz = (root / NPZ).read_bytes()
    for name, body in (("Fig5.dat", data), ("Fig5.npz", npz)):
        require(sha256(body).hexdigest() == check["sha256"][name].lower(), "Изменён " + name)
    require(meta["sha"] == sha256(npz).hexdigest(), "Подмена источника в метаданных")
    raw = zlib.decompress(data[4:])
    require(int.from_bytes(data[:4], "big") == len(raw) == COUNT * 72
            and sha256(raw).hexdigest() == check["sha256"]["Fig5.raw"].lower(), "Повреждена матрица Fig5")
    return list(struct.iter_unpack("<9d", raw))


def check_measurements(result, values):
    require(len(values) == 2, "Нужны две отметки")
    for model, value in zip(NAMES, values):
        ms = float(str(value).replace(",", "."))
        target = result[model]["end_ms"]
        require(math.isfinite(ms) and abs(ms - target) < .0005, f"{model}, ожидается {target} мс по концу такта")


class Material(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = []
        self.parts = []
        self.links = []
        self.task, self.source = [], []
        self.section = None
        self.portal = False

    def handle_starttag(self, tag, attrs):
        if tag in {"head", "style", "script", "template", "noscript"}:
            self.skip.append(tag)
        if not self.skip and tag == "a":
            self.links.append(dict(attrs).get("href", ""))
        if not self.skip:
            attributes = dict(attrs)
            self.portal |= attributes.get("id") == "fig5"
            if tag == "aside" and "taskTitle" in attributes.get("aria-labelledby", "").split():
                self.section = self.task
            if tag == "dialog" and attributes.get("id") == "source":
                self.section = self.source

    def handle_endtag(self, tag):
        if self.skip and self.skip[-1] == tag:
            self.skip.pop()
        if tag in {"aside", "dialog"}:
            self.section = None

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)
            if self.section is not None:
                self.section.append(data)


def normalize(parts):
    return " ".join(" ".join(parts).casefold().split()).replace("ё", "е")


def material(html):
    parser = Material()
    parser.feed(html)
    parser.close()
    whole = normalize(parser.parts)
    task = normalize(parser.task) if parser.portal else whole
    text = normalize(parser.source) if parser.portal else whole
    if parser.portal:
        require(text and task, "Проверьте разметку задания и условий эксперимента")
        require(DOI in parser.links or ARTICLE in parser.links, "Нет ссылки на первоисточник Fig5")
        require(re.search(r"\b8\s*000\s*гц|\b8\s*кгц", text)
                and re.search(r"\b3\s*200\s*такт", text) and re.search(r"\b400\s*мс", text),
                "Ожидается архив из 3200 тактов за 400 мс при 8 кГц")
        require(re.search(r"\b100\b.{0,20}\b300\s*мс", text) and re.search(r"\b1\s*мс", text),
                "Проверьте начало и длительность общих импульсов")
        require(re.search(r"перв\w*.{0,30}(?:максим|наибольш|пик)", text),
                "Поясните выбор первого отсчёта максимума")
    require("2022" in text and re.search(r"fig\s*5|рис\w*\.?\s*5", text)
            and (ARTICLE in parser.links or ("бахшиев" in text and "демчев" in text)),
            "Укажите статью и номер рисунка")
    require(re.search(r"архив|сохраненн\w* (?:данн|запис|расчет)|готов\w* запис", text),
            "Обозначьте происхождение архивных данных")
    for section in (task, text):
        require(re.search(r"\b105\b.{0,30}\b200\s*[\]»]?\s*мс\b", section)
                and re.search(r"максим|наибольш|пик", section), "Нужны окно 105–200 мс и цель измерения")
        require(re.search(r"(?:кон(?:ец|ц[аеуы])|завершени\w*|окончани\w*)\s+(?:каждого\s+)?(?:такт|шаг)", section),
                "Уточните привязку времени к концу такта")
    require(re.search(r"безразмер|условн\w* (?:единиц|ед\b)|\bу\.\s*е\.", whole)
            and not re.search(r"(?:потенциал\w*|выход\w*)\s*[,(/·:]?\s*(?:в )?(?:мв|mv|вольт)", whole),
            "Потенциал имеет условные безразмерные единицы")
    require(re.search(r"(?:общ\w*|одинаков\w*|один и тот же|един\w*)\s+(?:вход|стимул|сигнал|генератор|импульс)", text)
            or re.search(r"(?:вход|стимул|сигнал|генератор)\w*\s+(?:общ|одинаков)", text),
            "Нужно отделить общий вход от коэффициентов воздействия")
    require(re.search(r"\bgain\b|коэффициент\w* воздейств", text), "Не обозначен коэффициент Gain")
    numbers = text.replace(",", ".")
    for name, value in (("iaf", r"1(?:\.0+)?"), ("csnm", r"0\.30*")):
        v = rf"(?<![\d.]){value}(?!\d|\.\d)"
        require(re.search(rf"\b{name}\b[\s=:·—–()-]*(?:gain[\s=:·—–()-]*)?{v}", numbers)
                or re.search(rf"{v}\s+(?:для|у|в)\s+{name}\b", numbers), "Проверьте Gain модели " + name)
    require(re.search(r"нельзя|не (?:доказыв|означа|позволя|следу|объясня|устанавл|свидетельств)|ограничен\w*|только для", text),
            "Нужно указать границы интерпретации сравнения")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--html", type=Path)
    mode.add_argument("--sources-only", action="store_true")
    parser.add_argument("--measure", nargs=2, metavar=("CSNM_MS", "IAF_MS"))
    args = parser.parse_args()
    try:
        result = analyse(sources(args.root))
        if args.measure:
            check_measurements(result, args.measure)
        result["html_checked"] = not args.sources_only
        if not args.sources_only:
            path = args.html or args.root / "App/ResearchPortal/web/index.html"
            material(path.read_text(encoding="utf-8-sig"))
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, TypeError, KeyError, ET.ParseError, zlib.error, struct.error) as error:
        print(f"Fig5: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

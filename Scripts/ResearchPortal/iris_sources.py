"""Внешняя сверка Iris2022. PDF читается через pypdf только при явном запуске."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import zipfile

import iris_protocol as iris


PDF_SHA = "cfce6346eeebc7f9db8e23d2904e14dc801f31bde15173532948e376dbad2a74"
PAGE = 5
AUTHOR = "Data/author-stages.json"
CONTROL = "Data/IrisCompatibility/Iris2022.json"
ORIGIN = "Bin/Configs/StructuralTraining/Catalog/catalog.json · Iris2022.recorded"
PROVENANCE = iris.ROOT / "Docs/ResearchPortal/SourceCheck.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def table(page):
    # В авторском PDF после заголовка следуют номера этапов, затем одна строка
    # с 14 числами и отдельным контролем. Таблица завершает страницу.
    text = " ".join(page.split())
    caption = "Table 1. The number of incorrect answers when recognizing the entire dataset."
    heading = "Learning iteration instance 61 Arithmetic mean of instances"
    require(text.count(caption) == 1, "Страница 5. Не найдена однозначная подпись таблицы 1")
    row = text.split(caption)[1].split()
    labels = heading.split() + [str(i) for i in range(1, 15)]
    require(row[:-15] == labels and all(re.fullmatch(r"[0-9]+", x) for x in row[-15:]),
            "Таблица 1. Нарушен порядок этапов или отсутствует отдельная графа среднего паттерна")
    values = list(map(int, row[-15:]))
    require(values[-1] == 20, "Таблица 1. Изменён контроль среднего паттерна")
    return values[:-1], values[-1]


def publication(pdf):
    require(iris.digest(pdf) == PDF_SHA, "Контрольная сумма авторского PDF не совпала")
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise ValueError("Для проверки PDF нужен интерпретатор с пакетом pypdf") from exc
    return table(PdfReader(BytesIO(pdf)).pages[PAGE-1].extract_text())


def decode(raw):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            require(key not in obj, f"Повтор поля {key}")
            obj[key] = value
        return obj

    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)


def bundle(raw, expected_control=iris.CONTROL_SHA):
    with zipfile.ZipFile(BytesIO(raw)) as archive:
        def member(name):
            entries = [e for e in archive.infolist() if e.filename == name]
            require(len(entries) == 1 and 0 < entries[0].file_size <= 65536,
                    f"В ZIP нужен единственный непустой файл {name} допустимого размера")
            return archive.read(entries[0])

        manifest = decode(member("sources.json"))
        require(isinstance(manifest, dict), "Неверная опись архива сайта")
        author, saved = member(AUTHOR), member(CONTROL)
        for name, origin, content in ((AUTHOR, ORIGIN, author),
                                      (CONTROL, iris.CONTROL.relative_to(iris.ROOT).as_posix(), saved)):
            require(manifest.get(name) == [origin, iris.digest(content)],
                    f"Источник или контрольная сумма {name} не совпали с описью")
        # Этот файл описывает уже сохранённую реконструкцию с историей обучения.
        encoded = json.dumps(decode(saved), ensure_ascii=False, sort_keys=True,
                             separators=(",", ":"), allow_nan=False)
        require(iris.digest(encoded.encode()) == expected_control, "Изменена сохранённая реконструкция")
        return decode(author), {AUTHOR: iris.digest(author), CONTROL: iris.digest(saved)}


def compare(author, review, published, protocol):
    require(all(isinstance(rows, list) and len(rows) == 14 for rows in (author, review, protocol["stages"])),
            "В каждом представлении требуется 14 этапов")
    require(len(published) == 14 and published == protocol["publishedErrors"],
            "Итоги протокола расходятся с таблицей 1")
    canonical = sha256()
    errors = []
    for n, (row, other, ref, total) in enumerate(zip(author, review, protocol["stages"], published), 1):
        label = f"Этап {n}"
        require(isinstance(row, dict) and set(row) == {"D", "S", "bits"}, f"{label}. Неверный состав записи сайта")
        require(isinstance(other, dict) and set(other) == {"graph", "bits", "fp", "fn"},
                f"{label}. Неверный состав редакторской записи")
        for source, values, count in (("D", row["D"], 5), ("S", row["S"], 5), ("graph", other["graph"], 10)):
            require(isinstance(values, list) and len(values) == count and
                    all(type(x) is int and x > 0 for x in values), f"{label}. Неверные значения {source}")
        for key, offset in (("D", 0), ("S", 5)):
            for pos, value in enumerate(row[key]):
                require(value == other["graph"][offset+pos] == ref[key][pos],
                        f"{label}. Различается {key} на входе {pos+1}")
        bits = row["bits"]
        require(all(isinstance(b, str) and re.fullmatch("[01]{150}", b) for b in (bits, other["bits"])),
                f"{label}. Требуется 150 двоичных ответов")
        fp = fn = 0
        for i, decision in enumerate(bits, 1):
            require(decision == other["bits"][i-1] == ref["bits"][i-1], f"{label}. Различается ответ № {i}")
            target = 51 <= i <= 100
            fp += decision == "1" and not target
            fn += decision == "0" and target
        for k, value in (("fp", fp), ("fn", fn)):
            require(type(other[k]) is int and value == other[k] == ref[k], f"{label}. Неверный счётчик {k}")
        require(fp + fn == total, f"{label}. Сумма ошибок расходится с таблицей 1")
        errors.append(dict(stage=n, fp=fp, fn=fn, total=total))
        structure = [",".join(map(str, row[key])) for key in ("D", "S")]
        canonical.update(("|".join(structure + [bits]) + "\n").encode("ascii"))
    require(canonical.hexdigest() == protocol["recordsSha256"], "Отличается каноническая запись Iris2022")
    return errors


def verify(site_zip, review, pdf):
    published, mean = publication(pdf.read_bytes())
    raw_zip, raw_review = site_zip.read_bytes(), review.read_bytes()
    source = iris.read_json(PROVENANCE, "SourceCheck")["sha256"]
    for key, raw in (("Iris.zip", raw_zip), ("Iris2022.json", raw_review)):
        require(iris.digest(raw) == source[key].lower(), f"{key}. Другая версия файла относительно SourceCheck")
    author, members = bundle(raw_zip)
    protocol = iris.verify(iris.PROFILE, iris.CATALOG, iris.ARCHIVE, iris.CONTROL)
    errors = compare(author, decode(raw_review), published, protocol)
    require(protocol["recordsSha256"] == source["Iris.canonical"].lower(), "Расхождение с Iris.canonical")
    return dict(status="passed", version=1, experiment="Iris2022",
                publication=dict(doi="10.1088/1742-6596/2388/1/012036", page=PAGE, table=1,
                                 sha256=PDF_SHA, publishedErrors=published, meanPatternErrors=mean),
                website=dict(sha256=iris.digest(raw_zip), members=members, authorOrigin=ORIGIN),
                reviewSha256=iris.digest(raw_review), recordsSha256=protocol["recordsSha256"],
                profileSha256=protocol["profileSha256"], reconstructionSha256=iris.CONTROL_SHA,
                decisions=14*150, structures=14*10, stages=errors, newRun=False,
                conclusion="Суммы ошибок на 14 этапах совпали с таблицей 1. Средний паттерн проверен отдельно.",
                scope="Ответы и структура сверены по двум представлениям сохранённых данных. "
                      "В таблице статьи приведены только суммы ошибок. Архив сайта содержит выдержку из каталога "
                      "и отдельную запись реконструкции. Нового расчёта не было.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site-zip", type=Path, required=True, help="Сборка lab1231-iris-sequence.zip")
    parser.add_argument("--review", type=Path, required=True, help="Редакторский файл Iris2022.json")
    parser.add_argument("--pdf", type=Path, required=True, help="Авторский PDF с таблицей 1 на странице 5")
    parser.add_argument("--out", type=Path, help="Новый файл отчёта в формате JSON")
    args = parser.parse_args()
    try:
        report = verify(args.site_zip, args.review, args.pdf)
        text = json.dumps(report, ensure_ascii=False, indent=2)
        if args.out:
            with args.out.open("x", encoding="utf-8") as file:
                file.write(text + "\n")
        print(text)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))

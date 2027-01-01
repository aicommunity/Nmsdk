"""Read-only numerical witnesses for ScienceCatalog. No simulation, extraction or network."""
import argparse
from array import array
from ast import literal_eval
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
from html import unescape
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree as ET
import zipfile
import zlib

from iris_protocol import verify_records
from test_science_catalog import catalogs, encode, read, require

ROOT = Path(__file__).resolve().parents[2]
CATALOG = "App/ResearchPortal/web/ScienceCatalog.json"
NEURONS = "Docs/Audit/Neuron-Models-Comparison"
TRAIN = "Reports/StructTrainAutoPreset"
CLASSIC = "Reports/StructTrainClassic"
IRIS = "Docs/GUI/ExperimentCatalog/Results/IrisCompatibility"
# These are cross-work comparisons, not direct reproductions of the paper being discussed.
CROSS = {"02.02": ("N02", "site_only"), "03.01": ("2015", "mechanism"),
         "03.02": ("2015", "method"), "08.01": ("2022", "method"),
         "08.04": ("N02", "candidate"), "15.02": ("2015", "candidate")}
PAGES = {112: "principles cold", 113: "epochs snapshots", 114: "mean", 115: "additional recognition",
         116: "equal mixed", 117: "preset", 118: "fixed", 119: "multiclass", 120: "spike", 121: "calibration"}
STRUCTURAL = {topic: page for page, names in PAGES.items() for topic in names.split()}


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def matches(items, **fields):
    return [r for r in items if all(r[k] == v for k, v in fields.items())]


def one(items, **fields):
    values = matches(items, **fields)
    require(len(values) == 1, "Неоднозначная строка " + str(fields))
    return values[0]


def sha(data):
    return sha256(data).hexdigest()


def local(root, rel):
    require(bool(re.fullmatch(r"[a-zA-Z0-9._ +()/-]+", rel)) and not rel.startswith("/") and
            ".." not in rel.split("/"), "Недопустимый путь проекта")
    path = (root/rel).resolve(strict=True)
    require(path.is_relative_to(root.resolve()) and path.is_file(), "Файл вне комплекта")
    return path


def project_files(root, data, cards, inventory):
    variants = {v for x in cards.values() for v in x["variants"]}
    projects, checked = {}, set()
    for ref in sorted(variants):
        domain, _, name = ref.split(":")
        entry = data[ref]
        folder = root/"Bin"/inventory.CATALOGS[domain][1]
        ini = local(folder, entry["path"])
        projects[ref] = ini
        if domain == "structural":
            for filename, expected in entry["files"].items():
                file = local(ini.parent, filename)
                raw = file.read_bytes()
                require(sha(raw.replace(b"\r\n", b"\n")) == expected, name+" • "+filename)
                checked.add(file)
        else:
            model = (ini.parent/"Model_00.xml").read_bytes().replace(b"\r\n", b"\n")
            require(entry["source"] in (sha(model), sha(model.replace(b"\n", b"\r\n"))), name+" • XML")
    require(len(set(projects.values())) == 299, "Изменилось число разных проектов")
    return projects, len(checked)


def relations(cards, data, families):
    """Match the model register and topic URLs, independent of editorial hashes."""
    other, asymmetric, figures = {}, [], 0
    compared = {}
    anchors = {"cold22":"learner-22", "Equal":"Equal-22-A", "Mixed":"Mixed-22-A",
               "presetIII":"Audit-22-C", "fixed22":"RC-22-2", "MC01":"MC01Learner",
               "MC02":"MC02Learner", "Spike":"SpikeLearner", "pairs":"pair-2",
               "mean":"replay-2022-mean", "IrisOrder":"IrisOrder", "Iris2022":"Iris2022",
               "IrisMean2022":"IrisMean2022", "epoch-51-61":"epoch-51-61"}
    for ident, task in cards.items():
        topic = data[task["topic"]]
        page = task["page"]
        if task["topic"].startswith("structural:"):
            require(STRUCTURAL[topic["id"]] == page, ident+" • страница структурного обучения")
            for key in task["evidence"]:
                if key == "holdout":
                    # Aggregate validation table, not a stored project of this name.
                    require(ident == "29.03", "Таблица отложенной выборки")
                    continue
                ref = "structural:variant:"+anchors[key]
                if ref not in task["variants"]:
                    compared.setdefault(ident, []).append(anchors[key])
        else:
            require(parse_qs(urlsplit(topic["url"]).query)["id"] == [str(page)], ident+" • страница лаборатории")
        if task["listedInIndex"] != task["citedOnPage"]:
            asymmetric.append(ident)
        if not task["registered"]:
            require(task["relation"] in ("site_only", "candidate"), ident+" • косвенная связь")
        native = {v.split(":")[-1] for v in task["variants"] if v.startswith("neuron:variant:")}
        selected = set(task["evidence"]) & families.keys()
        if native:
            require((native - selected) == {"08.02": {"N05Edges"}, "28.08": {"Fig5"}}.get(ident, set())
                    and (selected - native) == {"28.04": {"Fig6_S1"}}.get(ident, set()),
                    ident+" • источник ряда")
            origins = {families[k] for k in native}
            require(len(origins) == 1, ident+" • группа проектов")
            if origins != {task["work"].split(":")[-1]}:
                other[ident] = (origins.pop(), task["relation"])
        if task["registered"]:
            label = data[task["work"]]["experiments"][topic["id"]]
            match = re.search(r"(рис|табл)\.\s*(\d+)(?:[–-](\d+))?", label, re.I)
            if match:
                marker = "F" if match[1].lower() == "рис" else "T"
                a, b = int(match[2]), int(match[3] or match[2])
                require(all(marker+str(i) in task["markers"] for i in range(a, b+1)),
                        ident+" • номера иллюстраций в каталоге")
                figures += 1
    require(other == CROSS and sorted(asymmetric) == ["08.03", "28.08"], "Неучтённое расхождение связей")
    require(compared == {"30.02":["Iris2022"], "30.06":["Equal-22-A"], "30.08":["Iris2022"]},
            "Неучтённый проект сравнения")
    return figures, compared


def doubles(raw):
    values = array("d")
    values.frombytes(raw)
    if sys.byteorder == "big":
        values.byteswap()
    return values


def original_signals(path, n):
    """Only the fixed binary64 NPY subset used by the registered archives."""
    result = {}
    with zipfile.ZipFile(path) as archive:
        files = archive.infolist()
        require(1 < len(files) <= 64 and sum(f.file_size for f in files) <= 32_000_000, "Объём NPZ")
        for item in files:
            require(item.filename.endswith(".npy"), "Состав NPZ")
            raw = archive.read(item)
            end = 10 + int.from_bytes(raw[8:10], "little")
            require(raw[:8] == b"\x93NUMPY\x01\x00" and end <= 1024, "Заголовок NPY")
            header = literal_eval(raw[10:end].decode("ascii").strip())
            rows, width = header["shape"]
            require(header["descr"] == "<f8" and header["fortran_order"] is False and
                    rows == n and width in range(1, 5) and len(raw)-end == n*width*8, "Формат NPY")
            data = doubles(raw[end:])
            for k in range(width):
                key = item.filename[:-4]+(f"[{k}]" if width > 1 else "")
                require(key not in result, "Повтор столбца")
                result[key] = data[k::width]
    return result


def signals(root, name, project, clock):
    lab = root/"Bin/Configs/NeuronLab/References"
    meta = read(lab/(name+".json"))
    original = root/NEURONS/"Reference-Neuron/Signals"/(name+".npz")
    n, hz, step = int(clock["release_ticks"]), int(clock["Hz"]), float(clock["clock_step_us"])
    require(0 < n <= 40000 and sha(original.read_bytes()) == clock["npz_sha256"] == meta["sha"]
            and meta["components"] == project["classes"] and meta["hz"] == project["hz"] == hz
            and meta["rows"] == project["ticks"] == n and meta["kind"] == project["kind"] == "archive",
            name+" • паспорт архива")
    source = original_signals(original, n)
    ticks = source.pop("tick_clock[0]")
    source["t0"] = source.pop("tick_clock[1]")
    require(all(ticks[i] == i and abs(source["t0"][i] - i*step*1e-6) < 1e-11 for i in range(n)),
            name+" • сетка времени")
    source["t1"] = array("d", (t + step*1e-6 for t in source["t0"]))
    cols = meta["columns"]
    require(cols == ["t0", "t1", *project["columns"]] and len(cols) == len(set(cols))
            and set(cols) == source.keys(), name+" • имена столбцов")
    packed = (lab/(name+".dat")).read_bytes()
    size = int.from_bytes(packed[:4], "big")
    require(size == n*len(cols)*8 <= 32_000_000, name+" • размер DAT")
    z = zlib.decompressobj()
    raw = z.decompress(packed[4:], size+1)
    require(len(raw) == size and z.eof and not z.unused_data and sha(raw) == project["control_sha256"],
            name+" • целостность DAT")
    flat = doubles(raw)
    for i, key in enumerate(cols):
        require(flat[i::len(cols)].tobytes() == source[key].tobytes() and all(map(math.isfinite, source[key])),
                name+" • NPZ и DAT • "+key)
    return source, dict(rows=n, nominalHz=hz, stepUs=step)


def edges(values):
    return [i for i, x in enumerate(values) if x > 0 and (not i or values[i-1] <= 0)]


def events(values, case):
    result = []
    for i, (flag, dt) in enumerate(zip(values[case+".Output[1]"], values[case+".Output[2]"])):
        if flag == 0:
            require(dt == -1, case+" • смещение без маркера")
        else:
            require(flag == 1 and 0 <= dt <= values["t1"][i]-values["t0"][i]+1e-12, case+" • время события")
            result.append(dict(tick=i, offsetMs=round(dt*1000, 9), timeMs=round((values["t0"][i]+dt)*1000, 9)))
    return result


def measurements(name, values, model, records):
    extra = {"Fig5": ("CSNM.Output[1]", "IaF.Output[1]"),
             "N02Size": ("NL1.LTZone.Output", "NL4.LTZone.Output")}
    for label, pair in (("NSmall1", ("N01Branch", "N01Nonlinear")), ("NIaF", ("IaFComparison", "IaFMidpoint")),
                        ("NRenshaw", ("N05Profile", "N05Return"))):
        if name in pair:
            extra[name] = (label+".LTZone.Output",)
    starts = {k: edges(v) for k,v in values.items() if k.endswith(".Signal") or k in extra.get(name, ())
              or k in ("PGenerator.Output", "Second.Output") or k.startswith("Pulse") and k.endswith(".Output")}
    result = {"fronts": {k: {"count": len(v), "firstThreeTicks": v[:3]} for k, v in starts.items()}}
    pulses = starts.get("PGenerator.Output", [])
    if name in ("N02Rate", "N03Capacity", "N05Profile", "N05Return", "N05Edges"):
        require(len(set(b-a for a, b in zip(pulses, pulses[1:]))) == 1, name+" • интервалы стимулов")
        result["lastInputTick"] = pulses[-1]
    if name == "N02Multi":
        result["lastFiveTicks"] = starts["Multi.Signal"][-5:]
    if name in ("N02Long", "N02Six"):
        trains = {k:v for k,v in starts.items() if k.endswith(".Signal")}
        result["counts32000"] = {k:sum(t < 32000 for t in v) for k,v in trains.items()}
        result["lastTicks"] = {k:v[-1] for k,v in trains.items()}
    if name == "N02Pace":
        require(not any(values["PGenerator.Output"]), "N02Pace • вход")
        result["range"] = {k:[min(v),max(v)] for k,v in values.items()
                           if k.endswith("GeneratorTrace") or k == "PGenerator.Output"}
    if name in ("Fig5","CSNMMethods"):
        result["events"] = {k: events(values,k) for k in (("IaF","CSNM") if name == "Fig5" else ("Reference",))}
        if name == "Fig5":
            window = [i for i,t in enumerate(values["t1"]) if .105 <= t <= .200]
            peaks = {k:max(window, key=values[k+".Output[0]"].__getitem__) for k in result["events"]}
            result["firstPeakMs"] = {k:round(values["t1"][i]*1000,6) for k,i in peaks.items()}
    if name in ("SingleComparison", "SlowComparison", "N02Size"):
        trees = [ET.fromstring((model/file).read_bytes()) for file in ("Model_00.xml","Parameters_00.xml")]
        def setting(cell, field):
            data = {float(tree.findtext(".//"+cell+"/Parameters/"+field)) for tree in trees}
            require(len(data) == 1, name+" • "+field)
            return data.pop()
        if name == "N02Size":
            require([setting(k,"Ns") for k in ("L1","L4")] == [1,4], "N02Size • размер")
            result["feedback"] = {k:setting(k,"FeedbackCoefficient") for k in ("L1","L4")}
            result["eventTicks"] = {k:v for k,v in starts.items() if k != "PGenerator.Output"}
        else:
            cell = name.removesuffix("Comparison")
            analog = values[cell+".Output[0]"]
            require(not any(values[cell+".Signal"]) and not any(values[cell+".Output[1]"]), name+" • генерация")
            result.update(mode=setting(cell,"Mode"), Ns=setting(cell,"Ns"), Nd=setting(cell,"Nd"),
                          maximum=round(max(analog),9), beforePulses=[round(analog[i-1],9) for i in pulses[:2]])
    if name.startswith(("Fig6_", "Fig7_", "Fig8_")):
        result["points"] = []
        for point in records:
            case = point["case"]
            if name.startswith("Fig8_"):
                tick = values[case+".Output[1]"].index(1.)
                offset = values[case+".Output[2]"][tick]
                require(0 <= offset <= values["t1"][tick]-values["t0"][tick], case+" • смещение")
                measured = (values["t0"][tick]+offset-values["t0"][pulses[0]])*1000
                unit = "ms"
            else:
                measured, unit = max(values[case+".Output[0]"]), "model_unit"
            require(unit == point["unit"] and abs(measured-float(point["reference"])) < 1e-10,
                    name+" • численный ориентир "+case)
            result["points"].append(dict(case=case, unit=unit, archive=round(measured,9),
                                         graph=round(float(point["paper"]),9), native=round(float(point["native"]),9)))
    return result


# Manual reading of work [5], author's 2012 PDF, leaf 7.
# L -> (feedback coefficient from the continuation of Table 1, Np from Fig. 5 right).
# These are source readings, not counts derived from an archived signal or the 2015 paper.
SIZE_2012 = {1:(1.7,7), 2:(1.2,5), 3:(1.,4), 4:(.9,3), 6:(.7,2)}


def size_counts(root, archive):
    proof = read(root/"Docs/ResearchPortal/ScienceSources.json")
    source = one(proof["works"], ref=5)
    require(source["year"] == 2012 and source["edition"] == "Авторская редакция" and
            source["primarySha256"] == "b8b058b673a66e7d0d20ab153394811e93373baec6de0098147b605da222d58a"
            and "T1" in source["pages"]["6"]["markers"] and "F5" in source["pages"]["7"]["markers"]
            and source["assignments"]["05.02"] == [86,"T1","F5"], "05.02 • редакция или рисунок")
    require(archive["feedback"] == {"L"+str(k):SIZE_2012[k][0] for k in (1,4)},
            "05.02 • коэффициенты таблицы 1")
    samples = table(root/NEURONS/"Results/N02-frequency/SizeSaved/Responses.csv")
    for channel,ticks in archive["eventTicks"].items():
        name = channel.rsplit(".",1)[0]
        rows = matches(samples, mode="saved", source=name)
        require(Counter(r["trial"] for r in rows) == {"1":1, "2":1} and
                all([int(r[k]) for k in ("count","first_tick","last_tick")] ==
                    [len(ticks),ticks[0],ticks[-1]] for r in rows), "05.02 • "+name)
    return {"L"+str(k):SIZE_2012[k][1] for k in (1,4)}


def gain_matrix(path):
    # The 64 kHz comparison has one input. MATLAB was sampled separately.
    kw = dict(Hz="64000", group="Fig5", case="CSNM")
    settings = matches(table(path/"Inputs.csv"), **kw)
    signals = matches(table(path/"Measurements.csv"), **kw)
    modes = {"C2":(.3,0), "C2Swap":(1.,0), "C3Swap":(.3,1), "C3":(1.,1)}
    reference = ("MATLAB","Article","BioMidpoint","Bio2Midpoint")
    original = ("Bio","Bio2")
    require(len(settings) == 16 and len(signals) == 24, "28.08 • состав серии")
    counts = {}
    for profile, (gain, inhibition) in modes.items():
        inputs = matches(settings, profile=profile)
        require(Counter(r["cell"] for r in inputs) == {c+profile+"_CSNM":1 for c in "NBMT"} and
                all(float(r["Gain"]) == gain and float(r["ref_inhibition"]) == float(r["inhibition"]) == inhibition
                    and float(r["ref_coeff"]) == float(r["coeff"]) == 1
                    and int(r["Hz"]) == 64000 and float(r["SecretionTC"]) == .001
                    and float(r["DissociationTC"]) == .005 and
                    math.isclose(float(r["Resistance"]),20_000_000/gain,rel_tol=1e-12)
                    for r in inputs), "28.08 • режим синапса "+profile)
        values = {}
        for method in reference+original:
            r = one(signals, profile=profile, implementation=method)
            times = list(map(float,r["events_ms"].split(";")))
            require(int(r["pre_events"]) == 1 and times and len(times) == int(r["count"])
                    and times == sorted(set(times)) and 0 <= times[0] <= times[-1] < 100
                    and abs(times[0]-float(r["first_ms"])) < 1e-8, "28.08 • события "+profile+" "+method)
            values[method] = len(times)
        for group in (reference,original):
            require(len({values[k] for k in group}) == 1, "28.08 • число разрядов по реализациям "+profile)
        counts[gain,inhibition] = values
    return [dict(gain=g, off=counts[g,0]["MATLAB"], on=counts[g,1]["MATLAB"],
                 bioOff=counts[g,0]["Bio"], bioOn=counts[g,1]["Bio"]) for g in (.3,1)]


def neuron_archives(root, projects, data):
    path = root/NEURONS
    clocks, info = table(path/"Reference-Neuron/Clocks.csv"), table(path/"Verified-Map.csv")
    curves = table(path/"Results/Paper-Check.csv")
    families, facts, stats = {}, {}, Counter()
    for key, ini in projects.items():
        if not key.startswith("neuron:"):
            continue
        p = data[key]
        name, folder = p["name"], p["path"].rsplit("/",1)[0]
        rows = matches(info, project=folder)
        require(rows == p["pairs"] and len({r["publication"] for r in rows}) == 1 and
                all(int(r["Hz"]) == p["hz"] for r in rows), name+" • карта реализаций")
        families[name] = rows[0]["publication"]
        samples, summary = signals(root, name, p, one(clocks, project=folder))
        records = matches(curves, group=name, Hz=str(p["hz"]), series="C4")
        require(records == p["paper"], name+" • таблица точек")
        summary.update(measurements(name, samples, ini.parent, records))
        facts[name] = summary
        stats.update(archives=1, ticks=summary["rows"], cells=summary["rows"]*len(samples),
                     channels=len(summary["fronts"]), points=len(summary.get("points",[])))
    require(stats == dict(archives=29, ticks=307695, cells=2650124, channels=65, points=34),
            "Неполная проверка архивов")
    facts["N02Size"]["paperCount"] = size_counts(root, facts["N02Size"])
    facts["gain107"] = gain_matrix(path/"Results/Table2022/Common64")
    marks = table(path/"Results/N03-Source/Events.csv")
    facts["figure04"] = {name:len(matches(marks,signal=name)) for name in ("input","Mixed","Slow")}
    facts["figure04"]["firstInputS"] = round(min(float(r["time_s"]) for r in matches(marks,signal="input")),6)
    return families, facts, stats


def iris_archive(root, projects, data):
    profile = data["structural:variant:Iris2022"]
    guide = read(root/"App/ResearchPortal/data/Iris2022.json")
    steps = verify_records(profile, guide, read(root/IRIS/"Iris2022.json"))
    paper = read(root/"Docs/ResearchPortal/IrisSourcesChecks.json")["sourceCheck"]["publication"]
    totals = [s["errors"] for s in steps]
    require(totals == paper["publishedErrors"] and (paper["page"], paper["table"]) == (5,1), "30.01 • таблица 1")
    for number,s in enumerate(steps,1):
        for prefix,kind in (("stage","shape"),("lag","timing")):
            key = f"structural:variant:replay-{prefix}-{number:02d}"
            entry = data[key]
            require(entry["sourceStage"] == number and entry["reconstruction"] == kind and
                    entry["recorded"] == [guide["authorRecords"][number-1]], "30.05 • "+key)
            for filename in ("Model_00.xml", "Parameters_00.xml"):
                tree = ET.fromstring((projects[key].parent/filename).read_bytes())
                for field, column in (("DendriteLength","D"),("NumSynapse","S")):
                    nodes = tree.findall(".//"+field)
                    require(len(nodes) == 1 and list(map(int,nodes[0].text.split())) == s[column],
                            "30.05 • "+key+" • "+field)
    changed = [[i,int(a),int(b)] for i,(a,b) in enumerate(zip(steps[3]["bits"],steps[4]["bits"]),1) if a != b]
    subsets = {str(s["stage"]):dict(fp=s["fp"],fn=s["fn"],iris51=s["response51"],iris61=s["response61"])
               for s in steps if s["stage"] in (6,8,9)}
    primary = dict(errors=totals, differentTotals=[], changedAnswers=0, changedStructures=0,
                   answers04to05=changed, changed04to05=[i for i,*_ in changed], selectivity=subsets,
                   first61=next(s["stage"] for s in steps if s["response61"]),
                   loss51=next(s["stage"] for s in steps if not s["response51"]))
    # The repository records deltas, not an independent second set of 2100 raw responses.
    contrast = read(root/"Docs/ResearchPortal/IrisPilotChecks.json")["contrast"]
    changes, affected, order = [], set(), totals.copy()
    for step, obj, after, before in contrast["changes"]:
        require(1 <= step <= 14 and 1 <= obj <= 150 and (step,obj) not in affected and
                {before,after} == {0,1} and int(steps[step-1]["bits"][obj-1]) == before,
                "30.02 • разности ответов")
        affected.add((step,obj))
        order[step-1] += 1 if before == int(51 <= obj <= 100) else -1
        changes.append(dict(stage=step,object=obj,IrisOrder=after,Iris2022=before))
    require(order == contrast["errors"] and contrast["equalResponses"] == 2100-len(changes)
            and contrast["equalStructure"] == 140, "30.02 • итоги")
    control = dict(errors=order, differentTotals=[i for i,(a,b) in enumerate(zip(totals,order),1) if a != b],
                   changedAnswers=len(changes), changedStructures=0, changes=changes)
    epochs = matches(table(root/"Docs/GUI/ExperimentCatalog/Results/epochs.csv"), case="epoch-51-61")
    require([int(r["stage"]) for r in epochs] == list(range(1,15)) and [int(r["paper"]) for r in epochs] == totals
            and all(int(r["console"]) == int(r["fn"])+int(r["fp"]) for r in epochs), "30.02 • серия")
    rows = table(root/CLASSIC/"EremenkoReproduction/objects.csv")
    require([int(r["id"]) for r in rows] == list(range(1,151)) and
            "".join(r["truth"] for r in rows) == "0"*50+"1"*50+"0"*50, "30.04 • выборка")
    mean = {k:sum(r["truth"]!=r[k] for r in rows) for k in ("archive","current","compat","reconstruction")}
    mean.update(archiveVsCompat=sum(r["archive"]!=r["compat"] for r in rows),
                corrected=sum(r["archive"]!=r["truth"]==r["reconstruction"] for r in rows),
                newErrors=sum(r["archive"]==r["truth"]!=r["reconstruction"] for r in rows))
    single, = read(root/IRIS/"IrisMean2022.json")["stages"]
    require("".join(r["reconstruction"] for r in rows) == single["bits"], "30.03 • средний паттерн")
    fp = sum(r["truth"]=="0" and r["reconstruction"]=="1" for r in rows)
    fn = sum(r["truth"]=="1" and r["reconstruction"]=="0" for r in rows)
    require((fp,fn) == (single["fp"],single["fn"]), "30.03 • структура ошибок")
    return dict(Iris2022=primary, IrisOrder=control, mean=mean,
                IrisMean2022=dict(paper=dict(errors=paper["meanPatternErrors"]),control=dict(errors=fp+fn,fp=fp,fn=fn)),
                **{"epoch-51-61":{"console":[int(r["console"]) for r in epochs]}})



def xml_conditions(project, name, lengths, synapses, step):
    for filename in ("Model_00.xml", "Parameters_00.xml"):
        tree = ET.fromstring((project.parent/filename).read_bytes())
        for field, expected in (("DendriteLength", lengths), ("NumSynapse", synapses),
                                ("SynapseResistanceStep", [step])):
            elements = tree.findall(".//"+field)
            require(len(elements) == 1 and list(map(int,elements[0].text.split())) == expected,
                    f"{name} • {filename} • {field}")


def training_inputs(projects, data, cards, sources, fixed, keys):
    """Distinguish a topical link from a named project with matching initial conditions."""
    verified = set()
    for task, prefix, modes in (("23.03","Equal","ABC"), ("23.04","Mixed","ABC"), ("23.06","RC","2345")):
        for target in keys:
            for mode in modes:
                name = f"{prefix}-{target}-{mode}"
                key = "structural:variant:"+name
                require(key in cards[task]["variants"] and data[key]["target"] == target,
                        task+" • проект и паттерн "+name)
                if prefix == "RC":
                    r = one(fixed, key=target, mode=mode, rep="1")
                else:
                    r = one(sources, key=target, mode=mode, scheme=prefix)
                xml_conditions(projects[key], name, json.loads(r["D0"]), json.loads(r["S0"]),
                               1_000_000_000 if prefix == "Mixed" else 86_000_000)
                verified.add(key)
    xml_conditions(projects["structural:variant:learner-22"], "learner-22", [1]*5, [1]*5, 1_000_000_000)
    return len(verified)+1


def training_tables(root, projects, data, cards):
    panel = matches(table(root/CLASSIC/"IrisColdPanel/measurements.csv"), key="22")
    result = {"cold22": {r["run"]: dict(iterations=int(r["N"]), ticks=int(r["ticks"]), seconds=float(r["seconds"]))
                         for r in panel}}
    require(len(panel) == len(result["cold22"]) == 3 and
            all(r["seconds"] == r["ticks"]/2000 for r in result["cold22"].values()), "30.06 • длительности")
    pairs = table(root/TRAIN/"SynapseComparison/pairs.csv")
    preset = matches(table(root/TRAIN/"Validation/comparison.csv"), version="III")
    keys = {r["key"] for r in preset}
    require(len(keys) == len(preset) == 13, "Набор паттернов III")
    for scheme in ("Equal", "Mixed"):
        result[scheme] = {}
        for mode in "ABC":
            rows = matches(pairs, scheme=scheme, mode=mode)
            require(len(rows) == 13 and {r["key"] for r in rows} == keys and
                    all(r["status"] == "complete" for r in rows), scheme+" • "+mode)
            seconds = sum(Decimal(r["train_s"]) for r in rows)
            result[scheme][mode] = dict(patterns=len(rows), modelSeconds=float(seconds))
    result["Equal"]["A"]["steps22"] = int(one(pairs, scheme="Equal", mode="A", key="22")["iterations"])
    complete, limits = (matches(preset, c_status=k) for k in ("complete", "limit"))
    require(len(complete)+len(limits) == len(preset) and
            all(float(r["C_train_s"]) == 100 and not r["C_spike"] for r in limits),
            "Нельзя считать превышение лимита отсутствием разряда")
    result["presetIII"] = {m: dict(patterns=len(rows), spikes=sum(int(r[m+"_spike"]) for r in rows))
                           for m,rows in (("A",preset),("B",preset),("C",complete))}
    result["presetIII"]["C"].update(completed=[int(r["key"]) for r in complete],
                                    unfinished=len(limits), limitSeconds=100)
    fixed = table(root/TRAIN/"FixedRC/pairs.csv")
    result["fixed22"] = {}
    for mode in "2345":
        sample = one(fixed, key="22", mode=mode, rep="1")
        counts = {k:int(sample[k]) for k in ("total","effective","tail")}
        require(counts["total"] == counts["effective"] + counts["tail"], "Число шагов • "+mode)
        result["fixed22"][mode] = counts

    def partition(row):
        counts = {k:int(row[k]) for k in ("correct","wrong","silent","multiple")}
        require(all(v >= 0 for v in counts.values()) and sum(counts.values()) == int(row["n"]),
                "Разбиение ответов по исходам")
        return dict(n=int(row["n"]), **counts)

    training = root/"Reports/StructuralTraining"
    summary = table(training/"summary.csv")
    for key in ("MC01","MC02","Spike"):
        row = one(summary, case=key, backend="Learner")
        result[key] = dict(counts=row["counts"], **partition(row))
    result["holdout"] = {}
    for r in table(training/"holdout.csv"):
        key = r["backend"]+"-"+r["condition"]
        require(key not in result["holdout"], "Повтор условия "+key)
        result["holdout"][key] = dict(threshold=float(r["threshold"]), ba=float(r["ba"]), **partition(r))
    result["pairs"] = {k:{field:data["structural:variant:"+k][field] for field in ("target","additional","managed")}
                       for k in ("pair-2","pair-3")}
    require(projects["structural:variant:pair-2"] == projects["structural:variant:pair-3"], "Общий проект пары")
    return result, training_inputs(projects, data, cards, pairs, fixed, keys)


def verify_facts(book, actual):
    expected = book["evidence"]
    require(actual.keys() == expected.keys(), "Изменился набор численных оснований")
    for name in sorted(actual):
        require(actual[name] == expected[name], "Не совпали численные основания • "+name)



def first_grid(body):
    table_html = re.search(r"<table\b[^>]*>(.*?)</table>", body, re.S)
    require(table_html, "В опубликованной статье отсутствует таблица")
    return [[" ".join(unescape(re.sub(r"<[^>]+>", " ", cell)).split())
             for cell in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", row, re.S)]
            for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", table_html[1], re.S)]


def site_check(root, site, cards, facts):
    """Optional, local editorial snapshot only. Do not copy articles into reports."""
    publication = read(site/"review/published.json")
    path = site/"build/articles.json"
    pages = {44} | {t["page"] for t in cards.values()}
    require(publication["approved"]["ed28kit/articles.json"] == sha(path.read_bytes())
            and pages <= set(publication["updated"]), "Утверждённая редакция страниц")
    articles = read(path)
    body = {i:articles[str(i)]["introtext"] for i in pages}
    bibliography = read(root/"Docs/ResearchPortal/Bibliography.json")
    require(sha(body[44].encode()) == bibliography["bibliography_html_sha256"], "Редакция библиографии")
    for ident, task in cards.items():
        refs = set(map(int,re.findall(r'id=44(?:&[^"#]*)?#ref(\d+)', unescape(body[task["page"]]))))
        require((task["ref"] in refs) == task["citedOnPage"], ident+" • ссылка из статьи")
    require("Equal-22-A" in body[112] and "Iris2022" in body[115],
            "30.06 и 30.08 • внешние сравнения на страницах без прямой привязки проектов")
    grain = first_grid(body[107])
    require([r[0] for r in grain[1:3]] == ["Выключено","Включено"], "Порядок условий на странице 107")
    for i, count in enumerate(facts["gain107"], 1):
        gain = float(grain[0][i].split("=")[1].replace(",","."))
        off,on = (int(re.search(r"(\d+) разряд", grain[row][i])[1]) for row in (1,2))
        require((gain, off, on) == (count["gain"], count["off"], count["on"]),
                "Страница 107 • усиление и торможение")
    saved = read(root/"Docs/ResearchPortal/ScienceSources.json")["site"]
    for number in (86,107):
        require(sha(body[number].encode()) == saved[str(number)]["bodySha256"], "Редакция страницы "+str(number))
    grid = first_grid(body[86])
    require(len(grid) == 6 and {int(row[0]): (float(row[1].replace(",",".")),int(row[2]))
                                for row in grid[1:]} == SIZE_2012, "Страница 86 • таблица 1 и рисунок 5")
    sample, = [r for r in first_grid(body[116]) if r[0] == "№ 22"]
    require(int(sample[1]) == facts["Equal"]["A"]["steps22"] and
            int(sample[3]) == facts["cold22"]["22-current"]["iterations"], "Страница 116 • серии № 22")
    return dict(pages=len(body)-1, bibliography=True, tablePages=[86,107,116], citationChecks=len(cards))


def records(book):
    return {t["id"]:dict(t, work=w["id"], ref=w["ref"]) for w in book["works"] for t in w["experiments"]}


def audit(root, book, site=None):
    data, _, _, inventory = catalogs(root)
    cards = records(book)
    projects, checked = project_files(root, data, cards, inventory)
    families, facts, stats = neuron_archives(root, projects, data)
    numbered, compared = relations(cards, data, families)
    facts.update(iris_archive(root, projects, data))
    training, initial = training_tables(root, projects, data, cards)
    facts.update(training)
    verify_facts(book, facts)
    stages = data["structural:variant:Iris2022"]["recorded"]
    both = [i for i,s in enumerate(stages,1) if s["bits"][50] == s["bits"][60] == "1"]
    selected = facts["Iris2022"]["selectivity"]
    focus = [int(i) for i in selected if int(i) in both]
    require(len(focus) == 2 and len(both) > 2, "30.08 • неоднозначность множества этапов")
    # These are advisory signals for manual review of the exercise, not text snapshots.
    review = []
    if not set(selected).issubset(re.findall(r"\b\d+\b",cards["30.08"]["question"])):
        review.append("30.08 • явно ограничить этапы сравнения")
    if "одном столбце" in cards["28.08"]["interpretation"].lower():
        review.append("28.08 • задавать условие через постоянное усиление")
    return dict(catalogSha256=sha(encode(book).encode()),
                scriptSha256=sha(Path(__file__).read_bytes().replace(b"\r\n", b"\n")),
                works=len(book["works"]), exercises=len(cards), evidence=len(facts),
                projectIds=len(projects), distinctProjects=len(set(projects.values())),
                structuralFiles=checked, trainingInputChecks=initial, neuron=stats, numberedLabels=numbered,
                crossWork=sorted(CROSS), outsideSelection=compared, oneWayLinks=["08.03","28.08"],
                iris=dict(bothInAll=both, bothInSelection=focus, differencesFromSummary=facts["IrisOrder"]["changedAnswers"],
                          corrected=facts["mean"]["corrected"], newErrors=facts["mean"]["newErrors"]),
                review=review, site=site_check(root,site,cards,facts) if site else None,
                scope="Сопоставление архивов и сохранённых таблиц. Без запуска моделей и повторного чтения статей из журналов.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--catalog", type=Path)
    parser.add_argument("--site", type=Path, help="Дополнительно сверить локальную утверждённую сборку сайта")
    args = parser.parse_args()
    if args.site and str(args.site).startswith(("//", "\\\\")):
        parser.error("Нужна локальная папка")
    result = audit(args.root, read(args.catalog or args.root/CATALOG), args.site)
    sys.stdout.buffer.write((json.dumps(result, indent=2, ensure_ascii=False)+"\n").encode())


if __name__ == "__main__":
    main()

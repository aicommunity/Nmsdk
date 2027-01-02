"""Static verification of the independent topic in research.js, without a model run."""
from copy import deepcopy
import json
from pathlib import Path
import re
import unittest
from xml.etree import ElementTree as ET
import zlib

from science_archive import doubles, edges, local, one, original_signals, read, require, sha, table

ROOT = Path(__file__).resolve().parents[2]
JS = ROOT/"App/ResearchPortal/web/research.js"
CELL = "CableNeuron3"
CHANNEL = CELL+".Soma1.ExcChannel."
SIGNAL = CHANNEL+"Output"
PROJECTS = ["CableNeuronMulti","CableNeuronMulti_Lengths"]


def configuration(root, entry):
    name = entry["name"]
    path = local(root/"Bin/Configs/SpikeSamples/NM-Neurons", entry["path"]).parent
    model = (path/"Model_00.xml").read_bytes().replace(b"\r\n",b"\n")
    require(entry["source"] in (sha(model),sha(model.replace(b"\n",b"\r\n"))), "Модель")
    params = []
    for filename in ("Model_00.xml","Parameters_00.xml"):
        tree = ET.fromstring((path/filename).read_bytes())
        values = []
        for field in ("ModelMaxLength","dx","D","Threshold"):
            node, = tree.findall(".//"+CELL+"//"+field)
            values.append(float(node.text.replace(",",".")))
        baseline, = tree.findall(".//"+CELL+"//ExcChannel//EL")
        require(float(baseline.text.replace(",", ".")) == -.07, "Уровень покоя")
        params.append(values)
    require(params[0] == params[1], "Параметры модели и проекта")
    length, pitch, diameter, threshold = params[0]
    ref = root/"Bin/Configs/NeuronLab/References"
    head = read(ref/(name+".json"))
    cols = head["columns"]
    require(head["kind"] == entry["kind"] == "current" and head["rows"] == entry["ticks"] == 400
            and head["hz"] == entry["hz"] == 2000 and {k:v for k,v in head["components"].items() if '.' not in k} == entry["classes"]
            and head["components"][CHANNEL[:-1]] == "NPulseChannelCable"
            and cols == ["t0","t1",*entry["columns"]] and len(set(cols)) == len(cols), "Запись текущей конфигурации")
    obj = (ref/(name+".dat")).read_bytes()
    size = int.from_bytes(obj[:4],"big")
    require(size == len(cols)*400*8 < 1_000_000, "Размер DAT")
    z = zlib.decompressobj()
    raw = z.decompress(obj[4:],size+1)
    require(z.eof and len(raw)==size and not z.unused_data and sha(raw)==entry["control_sha256"], "DAT")
    data = doubles(raw)
    values = data[cols.index(SIGNAL)::len(cols)]
    require(list(data[cols.index("PGenerator.Output")::len(cols)]) == [1,1]+[0]*398, "Импульс при 2 кГц")
    peak = values.index(max(values))
    t1 = data[peak*len(cols)+1]
    require(abs(t1-(peak+1)/2000)<1e-12, "Правая граница такта")
    return [name,length*1e6,pitch*1e6,diameter*1e6,threshold,round(max(values),6),round(t1*1000,6)]


def sweep(root):
    plans = read(root/"Docs/GUI/NeuronLab/Sweeps.json")["plans"]
    p = one(plans,index=8,model=PROJECTS[0])["series"]
    require(p["channel"] == SIGNAL == p["reference"] and p["metric"]==2 and p["label"]=="t max, ms"
            and p["x"]==CHANNEL+"ModelMaxLength" and p["y"]==CHANNEL+"dx"
            and p["repeats"]==1 and p["start"]==0 and p["end"]==.2, "Условия серии")
    grid = []
    for r in p["points"]:
        length, pitch = (round(r[name]*1e6,9) for name in ("x","y"))
        sample = r["value"]
        require(r["done"] and r["ticks"]==400 and sample == r["independentCheck"]
                and r["firstSample"] is (sample==.5) and length%pitch==0, "Контроль серии")
        grid.append([length,pitch,length-pitch,sample,round(r["maximum"],6)])
    require(len(grid)==6 and {(r[0],r[1]) for r in grid} == {(x,y) for x in (200,500,1000) for y in (50,100)}
            and [r[4] for r in grid if r[3]==.5] == [-.07]*3, "Состав серии")
    code = (root/"Libraries/Nmsdk-PulseLib/Core/NPulseChannelCable.cpp").read_text(encoding="utf-8-sig")
    compact = re.sub(r"\s+", "", code)
    require(all(t in compact for t in ("ModelMaxLength.GetData()/dx.GetData()",
                "Output(0,0)=Vm(t_points_number,x_points_number-1);",
                "Vm(0,i)=Vm(t_points_number,i);","dt.SetDataDirect(ModelMaxTime.GetData()/timePoints)")),
            "Проверьте положение узла и перенос состояния в реализации")
    return grid


def control(root):
    audit = root/"Docs/Audit/Neuron-Models-Comparison"
    info = read(audit/"Experiments/Cable.json")
    require(info["threshold"]==1 and info["stop_s"]==.03 and info["stimulus"]["start"]==.005
            and info["stimulus"]["width"]==.001 and info["channel"]["dx"]==1e-5
            and info["channel"]["D"]==2e-5 and info["initial"]["EL"]==-.07, "Паспорт 8 кГц")
    folder = audit/"Results/Cable"
    summary = table(folder/"Comparison.csv")
    pairs = []
    for mode, name in enumerate(("reset","continuous")):
        row = one(summary,variant=name,cell=CELL,Hz="8000",length_m="0.0002")
        series = original_signals(folder/(name+"-8000-0.0002.npz"),240)
        require(list(series["tick"])==list(range(240)) and
                all(abs(t-(i+1)/8000) < 1e-12 for i,t in enumerate(series["clock"])) and
                list(series["PGenerator.Output"]) == [0]*40+[1]*8+[0]*192, "Ось и стимул 8 кГц")
        for field, expected in (("ModelMaxLength",.0002),("TimeStep",8000),("dx",.00001),
                                ("D",.00002),("EL",-.07),("dt",float(row["dt_s"]))):
            require(set(series[CHANNEL+field])=={expected}, "Настройка 8 кГц • "+field)
        steps = int(row["steps"])
        require(abs(steps*float(row["dt_s"])-float(row["integrated_s"]))<1e-14, "Внутренний шаг")
        trace = series[SIGNAL]
        peak = trace.index(max(trace))
        flags = edges(series[CELL+".LTZone.Output"])
        require(flags == ([int(row["first_tick"])] if row["first_tick"] else [])
                and len(flags)==int(row["spikes"]) and peak==int(row["peak_tick"]) and
                max(trace)==float(row["peak_au"]), "Фронты и экстремум 8 кГц")
        pairs.append([mode,steps,round(max(trace),6),peak,flags[0] if flags else None])
    require(pairs[0][4] is None and (pairs[1][3]-pairs[1][4])*1000/8000==.25, "Временные метки")
    return pairs


def observations(root):
    catalog = read(root/"Bin/Configs/NeuronLab/catalog.json")
    article = one(catalog["articles"],id="110")
    require(article["models"] == PROJECTS and all("110" not in p["experiments"] for p in catalog["publications"]),
            "Статус самостоятельной темы изменился")
    return dict(projects=[configuration(root,one(catalog["projects"],name=n)) for n in PROJECTS],
                series=sweep(root),control=control(root))


def compare(data,expected):
    require(data.keys() == expected.keys(), "Набор измерений")
    for group in expected:
        require(data[group] == expected[group], "Несовпадение • "+group)


class CableStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = JS.read_text(encoding="utf-8-sig")
        cls.expected = observations(ROOT)
        cls.data = json.loads(re.search(r"^const cable110=(\{.*\});$",cls.js,re.M)[1])

    def test_records(self):
        compare(self.data,self.expected)
        article = one(read(ROOT/"Bin/Configs/NeuronLab/catalog.json")["articles"], id="110")
        self.assertIn(article["url"],self.js)
        self.assertIn(article["title"],self.js)
        self.assertIn("hash==='research/topic-110'",self.js)
        self.assertIn("link(route('topic-110')",self.js)

    def test_reject(self):
        for group,index,column,wrong in (("projects",1,1,200), ("series",0,2,200),
                                         ("series",2,3,0), ("control",1,4,53), ("control",0,1,63)):
            copy = deepcopy(self.data)
            copy[group][index][column] = wrong
            with self.subTest(field=group,row=index,col=column), self.assertRaises(ValueError):
                compare(copy,self.expected)


if __name__ == "__main__":
    unittest.main()

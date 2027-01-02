"""Verify the four classic project descriptions without opening or saving any project."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

from features import list_projects
from inventory import check_content, require

ROOT = Path(__file__).resolve().parents[2]
CLASSIC = Path("Bin/Configs/StructTrainClassic")
INCOMPLETE, CLASSIFIER, SERIES1, SERIES2 = (
    "2_seria_NT", "Autocreate2022.03.11 11_12_05", "relearning_1", "relearning_2")
# Hash the legacy annotations after normalising CRLF. They are separate from the 22 source files.
LEGACY = {
    INCOMPLETE: "8b36fad5a994c4bacc6c9de71e2c6f340f7dac23f53808ec7b976456c553d6f4",
    CLASSIFIER: "0a1a9b92525c16515847a60575672ddefd4ed20281495ba9991d95fb96853df0",
    SERIES1: "2c36221e5d92ca8e281e27015e6f58bbc677acda8c2d4ec175f52794372417ce",
    SERIES2: "4bf23f8752760e0dfbf51a323c719a31d55b8e5119b425e04b495750565f15ba",
}


def source(path):
    return (ROOT/path).read_bytes()


def description(data):
    text = data.decode("utf-8-sig")
    require(text.startswith("# ") and "\ufffd" not in text and "\0" not in text, "Invalid description")
    check_content(text)
    return text


def numbers(node, key):
    return [float(x) for x in node.findtext("Parameters/"+key).split()]


def entries(text):
    rows = list(csv.DictReader(text.splitlines()))
    selected = []
    for name in LEGACY:
        row, = [v for v in rows if v["configuration"] == "StructTrainClassic/"+name+"/project.ini"]
        scope = "manual-review" if name == INCOMPLETE else "candidate"
        require(row["readme"]=="1" and row["scope"]==scope, "Inventory status "+name)
        selected.append(row)
    paths = {f"Configs/StructTrainClassic/{name}/project.ini" for name in LEGACY}
    require(all(row["has_readme"] for row in list_projects(selected, paths)), "Feature index")


class ArchiveDescriptions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = {name:description(source(CLASSIC/name/"README.md")) for name in LEGACY}
        cls.manifest = json.loads(source(CLASSIC/"Prepared/manifest.json"))

    def test_inventory_and_sources(self):
        csv_text = source("Docs/GUI/ExperimentCatalog/Inventory.csv").decode("utf-8-sig")
        entries(csv_text)
        with self.assertRaises(ValueError):
            entries(csv_text.replace(INCOMPLETE+"/project.ini,manual-review",INCOMPLETE+"/project.ini,candidate"))
        for name,digest in LEGACY.items():
            path = CLASSIC/name
            old = source(path/"Description.rtf").replace(b"\r\n",b"\n")
            self.assertEqual(sha256(old).hexdigest(),digest)
            self.assertTrue(old.decode("cp1251").startswith("## "))
            config = source(path/"project.ini")
            self.assertIn(b"<ProjectDescriptionFileName>Description.rtf</ProjectDescriptionFileName>",config)
            self.assertIn(b"<ProjectAutoSaveFlag>1</ProjectAutoSaveFlag>",config)
        files = self.manifest["verbatim_configs"]
        self.assertEqual(len(files),22)
        self.assertEqual(len({record["path"] for record in files}),22)
        for record in files:
            parts = record["path"].replace("\\","/").split("/")
            self.assertIn(parts[0],LEGACY)
            self.assertEqual(len(parts),2)
            data = source(CLASSIC.joinpath(*parts)).replace(b"\r\n",b"\n")
            self.assertIn(record["sha256"],[sha256(v).hexdigest() for v in (data,data.replace(b"\n",b"\r\n"))])

    def test_incomplete(self):
        folder = CLASSIC/INCOMPLETE
        for filename in ("Model_00.xml","Parameters_00.xml"):
            self.assertIn(filename.encode(),source(folder/"project.ini"))
            self.assertFalse((ROOT/folder/filename).exists())
            self.assertIn(filename,self.docs[INCOMPLETE])
        self.assertIn("неполный",self.docs[INCOMPLETE].lower())
        trainer = ET.fromstring(source(CLASSIC/"Prepared/trainer/Parameters_00.xml"))
        subject = trainer.find("Model/Components/Subject")
        self.assertEqual(subject.get("Class"),"NNeuronTrainer")
        self.assertEqual(numbers(subject,"InputPattern"),self.manifest["dataset"][21]["pattern"])

    def test_classifier_activity(self):
        text = self.docs[CLASSIFIER]
        for filename in ("Model_00.xml","Parameters_00.xml"):
            model = ET.fromstring(source(CLASSIC/CLASSIFIER/filename))
            group = model.findall("Model/Components/*[@Class='NSpikeClassifier']")
            self.assertEqual(len(group),9)
            active, = [node for node in group if node.findtext("Parameters/Activity")=="1"]
            self.assertEqual((active.tag,numbers(active,"IsNeedToTrain"),numbers(active,"NumNeurons")),
                             ("SpikeClassifier9",[1],[10]))
            self.assertIn(active.tag,text)
            base = model.find("Model/Components/SpikeClassifier")
            self.assertEqual(numbers(base,"Activity"),[0])
            self.assertEqual(numbers(base,"InputPattern"),[0]*5)
            trainer = base.find("Components/NeuronTrainer1")
            self.assertEqual(numbers(trainer,"LTZThreshold"),[0.0115])
            self.assertEqual(numbers(trainer,"InputPattern"),[0.0944,0.0583,0.139,0.125,0.2])
            for prop in ("TrainingDendIndexes","TrainingSynapsisNum"):
                value = trainer.findtext("Components/Neuron/Parameters/"+prop)
                self.assertIn(" ".join(value.split()),text)

    def test_sequence_and_boundaries(self):
        learner = source("Libraries/Nmsdk-PulseLib/Core/NNeuronLearner.cpp")
        self.assertTrue(b'"InputPattern"' in learner and b'"DataFromFile"' not in learner)
        seq = self.manifest["warm_sequence"]
        ids = [row["id"] for row in seq]
        self.assertEqual(ids[:3],[22,37,22])
        self.assertEqual(len(ids),91)
        self.assertEqual(set(zip(ids,ids[1:])),{(a,b) for a in set(ids) for b in set(ids) if a!=b})
        self.assertEqual(len(set(ids)),10)
        values = []
        for i,name in enumerate((SERIES1,SERIES2)):
            folder = CLASSIC/name
            rows = source(folder/"input_data.txt").decode().splitlines()
            self.assertEqual([list(map(float,row.split())) for row in rows],[r["pattern"] for r in seq])
            self.assertTrue(all(len(r["pattern"])==5 and r["pattern"][-1]==.2 for r in seq))
            out = [x.split() for x in source(folder/"output_data.txt").decode().splitlines()]
            self.assertEqual(len(out),92-i)
            self.assertIn("содержит "+str(len(out))+" строк",self.docs[name])
            values.append(out)
            for filename in ("Model_00.xml","Parameters_00.xml"):
                model = ET.fromstring(source(folder/filename))
                cell = model.find("Model/Components/NeuronLearner")
                self.assertEqual(numbers(cell,"DataFromFile"),[i])
                self.assertEqual(numbers(cell,"IsNeedToTrain"),[1])
                self.assertEqual(len(numbers(cell,"InputPattern")),5)
                self.assertTrue(all(0<x<1e-300 for x in numbers(cell,"InputPattern")))
                for key in ("DendriteLength","NumSynapse"):
                    self.assertIn(key+" = "+cell.findtext("Parameters/"+key).strip(),self.docs[name])
                if i==0:
                    self.assertEqual(numbers(cell,"DendriteLength")+numbers(cell,"NumSynapse"),
                                     list(map(int,out[-1][:10])))
        self.assertEqual(values[0][:91],values[1])
        self.assertEqual(" ".join(values[1][0][:10]),"17 7 19 19 1 28 15 30 30 1")

    def test_gui_route(self):
        app = source("Rdk/Core/Application/UApplication.cpp").decode("utf-8-sig")
        self.assertLess(app.index("LoadFile(readme_path, config.ProjectDescription)"),
                        app.index("LoadFile(rtf_path, config.ProjectDescription)"))
        selection = app.split("LoadFile(readme_path, config.ProjectDescription)",1)[1]
        self.assertLess(selection.index('config.DescriptionFileName = "README.md"'),
                        selection.index("Project->SetConfig(config)"))
        qt = Path("Rdk/GUI/Qt")
        form = ET.fromstring(source(qt/"UGEngineControllWidget.ui"))
        self.assertIsNotNone(form.find(".//widget[@name='menuWindow']/addaction[@name='actionProjectDescription']"))
        engine = source(qt/"UGEngineControlWidget.cpp")
        self.assertTrue(b'connect(ui->actionProjectDescription' in engine)
        self.assertTrue(b'"designer.html#description", {ui->actionProjectDescription}' in engine)
        for lang in ("ru","en"):
            text = source("Bin/Help/"+lang+"/designer.html").decode("utf-8-sig")
            section = text.split('name="description"',1)[1].split("<h2>",1)[0]
            self.assertIn("README.md",section)
            self.assertIn("UTF-8",section)
            self.assertIn("Window → Project Description",section)
            self.assertIn("до открытия" if lang=="ru" else "before opening",section)

    def test_utf8_reader(self):
        qt = Path("Rdk/GUI/Qt")
        codec = b'NMSDK_QT_TEXT_STREAM_SET_CODEC(in, "UTF-8")'
        self.assertTrue(codec in source(qt/"UMarkdownViewerWidget.cpp"))
        for name in ("UProjectDescriptionWindow.cpp","UCreateConfigurationWizardWidget.cpp"):
            code = source(qt/name)
            self.assertLess(code.index(b'loadMarkdownFromFile(readmePath'),code.index(codec))
            self.assertLess(code.index(codec),code.index(b'NMSDK_QT_TEXT_STREAM_SET_CODEC(in, "Windows-1251")'))
        compat = source(qt/"NmsdkQtCompat.h")
        self.assertTrue(b'(stream).setCodec(codec)' in compat)
        utf8 = compat.split(b'qstricmp(codecName, "UTF-8")',1)[1].split(b'return;',1)[0]
        self.assertTrue(b'stream.setEncoding(QStringConverter::Utf8)' in utf8)

    def test_reject_legacy_in_place_of_utf8(self):
        with self.assertRaises(UnicodeDecodeError):
            description(source(CLASSIC/SERIES1/"Description.rtf"))
        with self.assertRaises(ValueError):
            description("# Испорчена кодировка \ufffd".encode())


if __name__=="__main__":
    unittest.main()

"""Static contract for installed RU help. No binaries, Git, network or build required.

Run directly, or through unittest discovery in the source tree. --manual is
the Help directory (not its ru subdirectory). Digests refer to reviewed JSON
values and the independent installed-component inventory, not file layout.
"""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
MANUAL = None
TYPE_HASH = "c600852007326ad3477502b690d8858c93176b61c58b760661ed6df5d8a48522"
PROPERTY_HASH = "2048037e3bc5c872aa2a723eb9a25fecb94a2b9bb88d4f14f227e329b6d377ee"
ADDRESS_HASH = "4dcd635bb1f06493811d48318908d131d605cc6940440ae95560db3f4abae7eb"
DECLARATION_HASH = "49919a80bad7c307b94c8891652dba7523e431dfe0f0e276a297cd2849145633"
PULSE = "Libraries/Nmsdk-PulseLib/Core/"
BASIC = "Libraries/Rdk-BasicLib/Core/"
CV = "Libraries/Rdk-CvBasicLib/Core/"
LIBRARIES = {
    "BasicLib": (BASIC+"UBCLLibrary.cpp", 13),
    "CvBasicLib": (CV+"Basic.cpp", 47),
    "HardwareLibrary": ("Libraries/Rdk-HardwareLib/Core/UHardwareLibrary.cpp", 11),
    "PulseLibrary": (PULSE+"NPulseLibrary.cpp", 254),
}
WINDOWS_ONLY = {"UFileDataset", "UMatrixSourceFileSep", "UUMatrixSourceFile"}
PILOT_HEADERS = {
    "Model": [CV+"UBAModel.h"],
    "UStatisticDoubleMatrix": [BASIC+"UStatistic.h"],
    "NPGenerator": [PULSE+"NSource.h", PULSE+"NPulseGenerator.h"],
    "NArticleNeuron": [PULSE+"NArticleNeuron.h"],
    "NNeuronLearner": [PULSE+"NNeuronLearner.h"],
    "NSPNeuronGen": [PULSE+"NNet.h", PULSE+"NPulseNeuron.h", PULSE+"NPulseNeuronCommon.h"],
    "NPulseGeneratorTransit": [PULSE+"NSource.h", PULSE+"NPulseGenerator.h"],
    "NPSynapseBio": [PULSE+"NPulseSynapse.h", PULSE+"NPulseSynapseCommon.h"],
}
FIG = "Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5"
IRIS = "Bin/Configs/StructuralTraining/Catalog/Profiles/Iris2022"
IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
UNSAFE = re.compile(r"[<\\\x00-\x1f]|://|#L\d+|\.(?:h|hpp|cpp|xml|json|csv|rules|py)\b|"
                    r"\b(?:Libraries|Rdk|Docs|Scripts|App|Bin|Tests)/|\b[A-Za-z]:/", re.I)


def require(ok, label):
    if not ok:
        raise ValueError(label)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def fingerprint(obj):
    return sha256(canonical(obj).encode()).hexdigest()


def unique(items):
    result = dict(items)
    require(len(items) == len(result), "Duplicate JSON field")
    return result


def decode(raw):
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)


def prose(text, russian=False):
    require(type(text) is str and text == text.strip() and not UNSAFE.search(text), "Unsafe guide text")
    if russian:
        require(re.search(r"[А-Яа-яЁё]", text), "Missing Russian explanation")


def check_type(row, families):
    require(set(row) == {"library", "registered", "cpp", "family", "windows", "linux", "purpose", "limit"},
            "Component fields")
    name = row["registered"]
    require(row["library"] in LIBRARIES and IDENTIFIER.fullmatch(name) and row["family"] in families and
            re.fullmatch(r"[A-Za-z_]\w*(?:<(?:double|int)>)?", row["cpp"], re.ASCII), "Invalid component")
    require(row["windows"] is True and row["linux"] is (name not in WINDOWS_ONLY), "Platform mismatch")
    prose(row["purpose"], True)
    prose(row["limit"], bool(row["limit"]))


def check_property(row):
    require(set(row) == {"property", "meaning", "limits", "unit", "scope"} and
            IDENTIFIER.fullmatch(row["property"]) and row["scope"] in ("type", "base", "family"),
            "Property contract")
    prose(row["meaning"], True)
    prose(row["unit"])
    prose(row["limits"])


def check_documents(guide, dictionary):
    require(set(guide) == {"schema", "locale", "title", "families", "components"} and
            type(guide["schema"]) is int and guide["schema"] == 1 and guide["locale"] == "ru",
            "Wrong guide version, language or private metadata")
    require(set(dictionary) == {"version", "language", "components"} and type(dictionary["version"]) is int
            and dictionary["version"] == 1 and dictionary["language"] == "ru", "Wrong property dictionary")
    prose(guide["title"], True)
    families = guide["families"]
    require(type(families) is dict and len(families) == 36, "Family count")
    for key, family in families.items():
        require(IDENTIFIER.fullmatch(key) and set(family) == {"title", "purpose", "limit"}, "Family fields")
        for text in family.values():
            prose(text, True)
    types = guide["components"]
    groups = dictionary["components"]
    require(type(types) is list and type(groups) is list and len(types) == len(groups) == 325, "Type coverage")
    names = set()
    triples, properties = [], {}
    for component, group in zip(types, groups):
        check_type(component, families)
        name, library = component["registered"], component["library"]
        require(name not in names and set(group) == {"library", "registered", "properties"} and
                (group["library"], group["registered"]) == (library, name) and
                type(group["properties"]) is list and group["properties"], "Missing, duplicate or wrong binding")
        names.add(name)
        for item in group["properties"]:
            check_property(item)
            key = name, item["property"]
            require(key not in properties, "Duplicate property")
            properties[key] = item
            triples.append((library, *key))
    require(len(properties) == 9680 and fingerprint(triples) == ADDRESS_HASH, "Observed property inventory changed")
    require({c["family"] for c in types} == set(families) and len({c["purpose"] for c in types}) == 325,
            "Orphan family or reused type description")
    require(Counter(item["scope"] for item in properties.values()) ==
            {"base": 2925, "family": 6087, "type": 668}, "Incorrect specificity")
    return properties


def active_cpp(text):
    """Ordinary C++ literals and comments in these files, not a general preprocessor."""
    tokens = r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/'
    clean = re.sub(tokens, lambda m: "\n"*m[0].count("\n") if m[0].startswith("/") else m[0], text, flags=re.S)
    # The registration source has a single simple, non-nested disabled block.
    return re.sub(r"^\s*#if\s+0\s*$.*?^\s*#endif\b[^\n]*", "", clean, flags=re.M | re.S)


@lru_cache(None)
def source(relative):
    return active_cpp((ROOT/relative).read_text(encoding="utf-8-sig", errors="replace"))


def registrations(types, library, code):
    compact = re.sub(r"\s+", "", code)
    require('ULibrary("'+library+'",' in compact, "Library constructor changed")
    if library == "PulseLibrary":
        head, stop, _ = compact.partition("return;")
        require(stop and "registerDendrites(" in head, "Registration boundary changed")
        compact = head  # exclude legacy examples after unconditional return
    literal = re.compile(r'UploadClass(?:<\w+>)?\("(\w+)",')
    found = Counter(literal.findall(compact))
    if library == "BasicLib":
        win = re.search(r"#ifdef\s+WIN32\b(.*?)#endif", code, re.S)
        require(win and set(literal.findall(re.sub(r"\s+", "", win[1]))) == WINDOWS_ONLY, "Windows-only branch")
    if library == "PulseLibrary":
        for table, count, uses, call in (
            ("preinh_syn_names", 15, 2, "preinh_syn_names[pi],syn"),
            ("preinh_mem_names", 15, 2, "preinh_mem_names[pi],membr"),
            ("preinh_neu_names", 15, 1, "preinh_neu_names[pi],n"),
            ("kFast", 8, 1, "kFast[fi].name,n"),
        ):
            bodies = re.findall(table+r"\[\]=\{(.*?)\};", compact)
            require(len(bodies) == uses and len(set(bodies)) == 1 and "UploadClass("+call+");" in compact,
                    "Registration table no longer drives this call")
            names = re.findall(r'"(\w+)"', bodies[0])
            require(len(set(names)) == len(names) == count, "Registration table changed")
            found.update(names)
        extra = re.findall(r'registerDendrites\("(\w+)",\d+\);', compact)
        require(len(extra) == 2 and "UploadClass(name,cell);" in compact, "Generated names changed")
        found.update(extra)
    expected = [r["registered"] for r in types if r["library"] == library]
    require(len(expected) == LIBRARIES[library][1] and all(found[n] == 1 for n in expected),
            "Public registration not found exactly once in "+library)


def declarations(fields):
    result = []
    for name, headers in PILOT_HEADERS.items():
        lines = [line for file in ["Rdk/Core/Engine/UContainer.h", *headers] for line in source(file).splitlines()
                 if "UProperty<" in line.replace(" ", "")]
        for (reg, field), value in fields.items():
            if reg != name:
                continue
            member = "LinksOrganizationMode" if field == "LinkOrganizationMode" else field
            pattern = re.compile(r"\b"+re.escape(member)+r"\b")
            hits = [line for line in lines if pattern.search(line)]
            require(len(hits) == 1, "Missing or ambiguous pilot declaration")
            result.append((name, field, re.findall(r"\bpt[A-Za-z]+", hits[0]), value["unit"]))
    require(len(result) == 294 and fingerprint(sorted(result)) == DECLARATION_HASH,
            "Pilot field role, name or unit changed")


def profile(model, fig, with_links):
    expected = ({"Model": "Model", "PGenerator": "NPGenerator", "CSNM": "NArticleNeuron", "IaF": "NArticleNeuron",
                 "Recorder": "UStatisticDoubleMatrix"} if fig else {"Model": "Model", "Subject": "NNeuronLearner"})
    nodes = model.findall(".//*[@Class]")
    require(len(nodes) == len(expected) and {n.tag:n.get("Class") for n in nodes} == expected, "Profile types")
    values = {}
    for node in nodes:
        params = list(node.find("Parameters"))
        values[node.tag] = {p.tag:" ".join("".join(p.itertext()).split()) for p in params}
        require(len(params) == len(values[node.tag]), "Repeated XML assignment")
    if fig:
        conditions = {"PGenerator": dict(Amplitude=1, Frequency=5, Delay=.1, PulseLength=.001),
                      "CSNM": dict(Gain=.3, Mode=3), "IaF": dict(Gain=1, Mode=2),
                      "Recorder": dict(AverageMode=0, NumSkipSteps=0, TimeInterval=0, OrderIndexToFileNameFlag=1)}
        if with_links:
            links = [(s.findtext("Item"), s.find("Item").get("Name"), t.text, t.get("Name"))
                     for s in model.findall(".//Links/elem") for t in s.findall("Connector")]
            expected_links = [("PGenerator", "Output", n, "Input") for n in ("IaF", "CSNM")]
            expected_links += [(n, "Output", "Recorder", "InputMatrixData") for n in ("PGenerator", "IaF", "CSNM")]
            require(sorted(links) == sorted(expected_links), "Fig5 wiring")
    else:
        conditions = {"Subject": dict(NumInputDendrite=5, CalculateMode=1, SpikesFrequency=1.5, ExperimentNum=4,
                                       HistoricalCompatibility=2, FixedLTZThreshold=.0115, UseFixedLTZThreshold=0)}
        subject = values["Subject"]
        require([subject[k] for k in ("NeuronClassName", "PulseGeneratorClassName", "SynapseClassName")] ==
                ["NSPNeuronGen", "NPulseGeneratorTransit", "NPSynapseBio"], "Iris selection")
        for column in ("InputPattern", "AdditionalInputPattern"):
            element = model.find(".//Subject/Parameters/"+column)
            require(element.get("Rows") == "5" and element.get("Cols") == "1" and
                    len(subject[column].split()) == 5 and float(subject[column].split()[-1]) == .2, "Iris inputs")
    for node, checks in conditions.items():
        for key, value in checks.items():
            require(float(values[node][key]) == value, "Pilot parameter changed")
    return expected, values


class ComponentGuideTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT/"Scripts/ResearchPortal"))
        try:
            from inventory import check_content
        finally:
            sys.path.pop(0)
        data = (MANUAL or ROOT/"Bin/Help")/"ru/components"
        cls.guide = decode((data/"ComponentGuide.json").read_bytes())
        cls.dictionary = decode((data/"properties.json").read_bytes())
        for obj in (cls.guide, cls.dictionary):
            check_content(canonical(obj))
        cls.fields = check_documents(cls.guide, cls.dictionary)
        cls.types = cls.guide["components"]

    def test_reviewed_content(self):
        self.assertEqual(fingerprint(self.guide), TYPE_HASH, "New type text requires review")
        self.assertEqual(fingerprint(self.dictionary), PROPERTY_HASH, "New property text requires review")

    def test_registrations(self):
        for library, (path, _) in LIBRARIES.items():
            registrations(self.types, library, source(path))

    def test_roles_and_units(self):
        declarations(self.fields)
        for name, unit in (("UStatisticDoubleMatrix", "с"), ("BStatisticSimple", "мс")):
            self.assertEqual(self.fields[name, "TimeInterval"]["unit"], unit)
        self.assertEqual(self.fields["NArticleNeuron", "Output"]["unit"], "")

    def test_caveats(self):
        grid = re.sub(r"\s+", "", source(PULSE+"NPulseGridChannels.h"))
        self.assertTrue("returnPotential.GetData()<Threshold.GetData();" in grid, "Grid pulse threshold")
        self.assertTrue("OutputPotential(0,0)=ThresholdOff.GetData();" in grid, "Grid fallback value")
        self.assertNotEqual(self.fields["NPulseLTZoneIaFGrid", "ThresholdOff"]["limits"],
                            self.fields["NPulseLTZoneIaF", "ThresholdOff"]["limits"])
        trainer = re.sub(r"\s+", "", source(PULSE+"NNeuronTrainer.cpp"))
        self.assertTrue(re.search(r"case6:\{if\(!is_synchronizated\)res=SomaSynchronizePattern\(\);"
                                  r"if\(is_synchronizated\)res=SomaSynapseNormalization\(\);", trainer),
                        "Trainer synchronisation branch")
        net = re.sub(r"\s+", "", source(PULSE+"NNet.cpp"))
        for mode in ("Multilayer", "Receptor", "FullRadius"):
            self.assertTrue(re.search(r"NNet::BuildLinksStructure"+mode+r"\([^)]*\)\{returnfalse;\}", net),
                            "Network branch "+mode)
        for key, phrase in [(("NArticleNeuron", "Gain"), "0,3 у CSNM"),
                            (("NNeuronLearner", "HistoricalCompatibility"), "2 — режим Iris2022"),
                            (("UStatisticDoubleMatrix", "AverageMode"), "при расширении буфера"),
                            (("NPulseLTZoneIaFGrid", "ThresholdOff"), "не участвует"),
                            (("NAfferentNeuron", "SomaSumPotential"), "не выполняется")]:
            item = self.fields[key]
            self.assertIn(phrase, item["meaning"]+" "+item["limits"])

    def test_projects(self):
        assigned, additional = set(), []
        for folder, frequency, count in ((FIG, 8000, 56), (IRIS, 2000, 36)):
            directory = ROOT/folder
            ini = (directory/"project.ini").read_text(encoding="utf-8-sig", errors="replace")
            for tag, text in (("GlobalTimeStep", str(frequency)), ("DefaultTimeStep", str(frequency)),
                              ("UseIndTimeStepFlag", "0")):
                self.assertEqual(re.findall(fr"<{tag}>(.*?)</{tag}>", ini), [text])
            types, values = profile(ET.parse(directory/"Model_00.xml").getroot(), folder == FIG, True)
            self.assertEqual((types, values), profile(ET.parse(directory/"Parameters_00.xml").getroot(),
                                                     folder == FIG, False))
            self.assertEqual(sum(map(len, values.values())), count)
            for name, params in values.items():
                for field in params:
                    pair = (types[name], field)
                    if pair in self.fields:
                        assigned.add(pair)
                    else:
                        additional.append((name, field))
        self.assertEqual(len(assigned), 78)
        self.assertCountEqual(additional, [(n, "MemoryMonitor") for n in ("Model", "Recorder", "Subject")])

    def test_reject_ambiguous_or_internal_data(self):
        with self.assertRaises(ValueError):
            decode(b'{"schema":1,"schema":1}')
        row = self.types[0]
        for edit in (dict(registration={}), dict(check="internal"), dict(linux=True),
                     dict(purpose=""), dict(purpose="<img>"), dict(limit="Docs/example.cpp#L99")):
            with self.assertRaises(ValueError):
                check_type({**row, **edit}, self.guide["families"])
        field = self.fields["NArticleNeuron", "Gain"]
        for edit in (dict(scope=""), dict(unit="file://example"), dict(meaning=""), dict(role="x")):
            with self.assertRaises(ValueError):
                check_property({**field, **edit})
        with self.assertRaises(ValueError):
            check_documents(self.guide, {**self.dictionary, "components": self.dictionary["components"][:-1]})
        with self.assertRaises(ValueError):
            check_documents(self.guide, {**self.dictionary,
                              "components": list(reversed(self.dictionary["components"]))})

    def test_reject_wrong_unit_or_class(self):
        fields = dict(self.fields)
        fields["UStatisticDoubleMatrix", "TimeInterval"] = {**fields["UStatisticDoubleMatrix", "TimeInterval"],
                                                            "unit": "мс"}
        with self.assertRaises(ValueError):
            declarations(fields)
        lib = "PulseLibrary"
        text = source(LIBRARIES[lib][0])
        replaced = re.sub(r'UploadClass\s*\(\s*"NPGenerator"\s*,', 'UploadClass("Example",', text)
        with self.assertRaises(ValueError):
            registrations(self.types, lib, active_cpp(replaced+'\n/* UploadClass("NPGenerator",p); */'))

    def test_reject_wrong_profile(self):
        model = ET.parse(ROOT/FIG/"Model_00.xml").getroot()
        model.find(".//CSNM/Parameters/Gain").text = "1"
        with self.assertRaises(ValueError):
            profile(model, True, True)
        model = ET.parse(ROOT/IRIS/"Model_00.xml").getroot()
        model.find(".//Subject/Parameters/HistoricalCompatibility").text = "1"
        with self.assertRaises(ValueError):
            profile(model, False, True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--manual", type=Path)
    args, other = parser.parse_known_args()
    ROOT, MANUAL = args.source.resolve(), args.manual
    unittest.main(argv=[sys.argv[0], *other])

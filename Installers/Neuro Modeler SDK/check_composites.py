"""Regression test for the console validator, executed on private project copies."""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET


def test(bin_dir):
    configs = bin_dir / "Configs"
    console = bin_dir / "Platform/Win/NeuroModelerConsole.exe"
    src = configs / "StructuralTraining/Catalog/catalog.json"
    catalog = json.loads(src.read_bytes())
    projects = {p["name"]: configs / p["path"] for p in catalog["projects"]}
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)

        def validate(project, expected, message=b""):
            proc = subprocess.run(
                [console, "--check-config", project], cwd=root,
                env=dict(os.environ, TMP=str(root), TEMP=str(root), NMSDK_LAB_HOME=str(root / "home")),
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60,
            )
            if proc.returncode != expected or message not in proc.stdout:
                raise RuntimeError(f"{project}: exit {proc.returncode} {proc.stdout[-700:]!r}")

        for name in ("Equal-22-C", "MC01Learner", "MC03Trainer", "PCAReplay"):
            ini = projects[name]
            shutil.copytree(ini.parent, root / name)
            validate(root / name / ini.name, 0)

        # The source of a one-class classifier must be valid even outside the lab.
        ini = projects["Legacy-XOR"]
        folder = root / "xor"
        shutil.copytree(ini.parent, folder)
        validate(folder / ini.name, 2, b"Errors: 0")  # legacy Description.rtf
        # Reintroduce the old dangling connection only in a negative fixture.
        path = folder / "Model_00.xml"
        doc = ET.parse(path)
        links = doc.find("./Model/Links")
        link = ET.SubElement(links, "elem", Type="ULink")
        for tag, port, component in (("Item", "Output", "InhSynapse1"),
                                     ("Connector", "SynapticInputs", "InhChannel")):
            side = ET.SubElement(link, tag, Type="ULinkSide", Index="-1", Name=port)
            side.text = "Classifier.OrNeuron1.Soma1." + component
        links.set("Size", str(len(links)))
        doc.write(path, encoding="utf-8")
        validate(folder / ini.name, 1, b"Classifier.OrNeuron1.Soma1.InhSynapse1")

        # A detached LogicalNot trainer used to clear whichever input was
        # allocated first. Verify both orders and a real unresolved endpoint.
        folder = root / "lengths"
        shutil.copytree(configs / "SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Lengths_ver94",
                        folder)
        validate(folder / "project.ini", 2, b"Errors: 0")
        path = folder / "Model_00.xml"
        doc = ET.parse(path)
        children = doc.find("./Model/Components/StatePredictor/Components")
        children[0], children[1] = children[1], children[0]
        doc.write(path, encoding="utf-8")
        validate(folder / "project.ini", 2, b"Errors: 0")
        endpoint = "StatePredictor.InputNeuron1.Neuron.Dendrite1_17.ExcSynapse1"
        source = next(item for item in doc.findall("./Model/Links/elem/Item") if item.text == endpoint)
        source.text = endpoint + "Missing"
        doc.write(path, encoding="utf-8")
        validate(folder / "project.ini", 1, source.text.encode())

        ini = projects["epoch-51-61"]
        folder = root / "empty"
        shutil.copytree(ini.parent, folder)
        for name in ("Model_00.xml", "Parameters_00.xml"):
            path = folder / name
            doc = ET.parse(path)
            doc.find("./Model/Components").clear()
            links = doc.find("./Model/Links")
            if links is not None:
                links.clear()
                links.attrib.update(Type="ULinksList", Size="0")
            doc.write(path, encoding="utf-8")
        validate(folder / ini.name, 1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bin", type=Path, help="Bin folder of an extracted release")
    test(parser.parse_args().bin.resolve())
    print("Validated six dynamic composites, reversed input order and three negative controls")

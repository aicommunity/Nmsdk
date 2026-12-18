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

        def validate(project, expected):
            proc = subprocess.run(
                [console, "--check-config", project], cwd=root,
                env=dict(os.environ, NMSDK_LAB_HOME=str(root / "home")),
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60,
            )
            if proc.returncode != expected:
                raise RuntimeError(f"{project}: exit {proc.returncode} {proc.stdout[-700:]!r}")

        for name in ("Equal-22-C", "MC01Learner", "MC03Trainer", "PCAReplay"):
            ini = projects[name]
            shutil.copytree(ini.parent, root / name)
            validate(root / name / ini.name, 0)
        # Reject genuinely missing children in the original one-class model.
        # The lab removes the invalid endpoint on creating its working copy.
        ini = projects["Legacy-XOR"]
        shutil.copytree(ini.parent, root / "xor")
        validate(root / "xor" / ini.name, 1)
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
    print("Validated four dynamic composites and two negative controls")

"""Read the actual generator, channel and LTZ outputs with native statistic recorders."""

import shutil
import sys
import xml.etree.ElementTree as ET

from check import base, run, work


def recording(label, case="measure", seconds=0.68, src=None):
    model = base.parent / "SpikeSamples/NM-Neurons/Article2022/Fig5/Model_00.xml"
    template = ET.parse(model).find(".//Recorder")
    sample = work / "inputs" / label / case
    if not sample.exists():
        shutil.copytree(src or work / "subset", sample)
        file = sample / "Model_00.xml"
        tree = ET.parse(file)
        parts = tree.find("Model/Components")
        links = tree.find("Model/Links")
        parts.append(template)
        names = [
            "Subject.Neuron.LTZone.OutputPotential",
            "Subject.Neuron.LTZone.Output",
        ]
        for i, n in enumerate([12, 17, 11, 12, 1], 1):
            root = "Subject.Neuron."
            leaf = root + f"Dendrite{i}_{n}."
            names += [
                f"Subject.Source{i}.Output",
                leaf + "ExcSynapse1.Output",
                leaf + "ExcChannel.Output",
                root + f"Dendrite{i}_1.ExcChannel.Output",
                root + f"Soma{i}.ExcChannel.Output",
            ]
            if i < 5:
                names.append(leaf + "ExcSynapse2.Output")
        if case == "epoch-start":
            names = [
                "Subject.Source1.Output",
                "Subject.Neuron.Dendrite1_6.ExcChannel.Output",
            ] + [
                f"Subject.Neuron.Dendrite1_6.ExcSynapse{i}.Output" for i in range(1, 14)
            ]
        if case.startswith("fan-clean"):
            names = [
                "Subject.Source1.Output",
                "Subject.Neuron.Dendrite1_12.ExcChannel.Output",
            ] + [
                f"Subject.Neuron.Dendrite1_12.ExcSynapse{i}.Output"
                for i in range(1, 23)
            ]
            tree.find("Model/Components/Subject/Parameters/Delay").text = "0"
            par = sample / "Parameters_00.xml"
            pt = ET.parse(par)
            pt.find("Model/Components/Subject/Parameters/Delay").text = "0"
            pt.write(par, encoding="utf-8")
            (sample / "input_data.txt").write_text(
                "0.0005 0.1 0.12 0.1 0.2\n0.1 0.1 0.12 0.1 0.2", encoding="ascii"
            )
        for tag in dict.fromkeys(names):
            obj, field = tag.rsplit(".", 1)
            group = next(
                (x for x in links if x[0].text == obj and x[0].get("Name") == field),
                None,
            )
            if group is None:
                group = ET.SubElement(links, "elem", Type="ULink")
                ET.SubElement(
                    group, "Item", Type="ULinkSide", Index="-1", Name=field
                ).text = obj
            ET.SubElement(
                group, "Connector", Type="ULinkSide", Index="-1", Name="InputMatrixData"
            ).text = "Recorder"
        links.set("Size", str(len(links)))
        tree.write(file, encoding="utf-8")
    r = run(label, case, seconds, save=False, src=sample)
    print(label, r["stages"], flush=True)


if __name__ == "__main__":
    for key in sys.argv[1:]:
        if key.startswith("+"):
            recording(key[1:], "fan-clean", 0.005)
        else:
            recording(key)

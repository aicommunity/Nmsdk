"""Observe the first training stimulus, then independently read the first closed graph."""

import json

import numpy as np
from check import base, run, work
from record import recording

rows = []
for label in ["old", "head", "init_uninit", "keepInit", "init"]:
    src = base / "epoch-51-61"
    recording(label, "epoch-start", 0.178, src=src)
    path = work / "out" / label / "epoch-start-1/StatisticLog"
    active = []
    for i in range(1, 14):
        values = np.loadtxt(
            path / f"Subject.Neuron.Dendrite1_6.ExcSynapse{i}.Output.txt"
        )
        if values[:, 2].max() > 0:
            active.append(i)
    data = run(label, "epoch-51-61", 3.4, save=False)
    before = label in ("old", "init_uninit")
    assert active == list(range(1, 5 if before else 14)), label
    assert data["exit"] == 0 and data["stages"][0]["graph"] == [
        6,
        12,
        9,
        11,
        1,
        14 if before else 13,
        22,
        18,
        21,
        1,
    ], label
    rows.append(
        {
            "label": label,
            "active": active,
            "structure": data["stages"][0]["graph"],
            "exe": data["sha"],
        }
    )
    (work / "epoch1.json").write_text(json.dumps(rows, indent=2))
    print(rows[-1], flush=True)

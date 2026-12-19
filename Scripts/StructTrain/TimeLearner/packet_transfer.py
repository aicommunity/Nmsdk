"""Cross the two open solutions at fixed geometry or fixed electrical settings.
Run from the experiment folder with the compiled check_packet_transfer binary.
No search for parameters and no feedback from independent test examples.
"""
from pathlib import Path
import json
import subprocess


def read(f):
    return json.loads(Path(f).read_bytes())


def calculate(m, target, shape, electric):
    t = read(f"ref/{target}/{m}-train.json")
    inputs = [t["target"]] + t["calibration"]
    fit = read(f"ref/{target}/{m}-model.json")
    s = read(f"ref/{shape}/{m}-model.json")["request"]
    p = read(f"ref/{electric}/{m}-model.json")["request"]
    if m == "D":
        assert not s.get("tip")
        params = [s["length"], s["site"], s.get("middle_contacts", 2),
                  p["resistance"], p["shared_resistance"], p["middle_scale"], p["distal_scale"]]
    else:
        assert s["gain"] == p["gain"] and s["turn_on"] == p["turn_on"]
        params = [p["gain"], p["turn_on"], *s["delays"]]
    data = " ".join(map(str, [m, *params, *sum(inputs, [])]))
    output = subprocess.check_output(["./check_packet_transfer"], input=data, text=True, timeout=120)
    rows = []
    for line in output.splitlines():
        x, y, i, e, j, l = line.split()
        rows.append(dict(inner=[int(x),int(y)], early_tick=int(i), early=float(e),
                         late_tick=int(j), late=float(l), peak=max(float(e), float(l))))
    assert len(rows) == (26 if m == "D" else 24)
    assert [r["inner"] for r in rows[:17]] == [a[1:3] for a in inputs]
    hi = rows[0]["late"]
    early = rows[0]["early"]
    worst = max(range(1,17), key=lambda i:rows[i]["peak"])
    low = max(early, rows[worst]["peak"])
    bound = max([early] + [v["peak"] for v in rows[17:]])
    if shape == electric == target:
        assert abs(bound-fit["stability"]["low"]) < 1e-10
        assert abs(hi-fit["late_max"]) < 1e-10 and abs(early-fit["early_max"]) < 1e-10
        assert abs(rows[worst]["peak"]-fit["foil_max"]) < 1e-10
        saved = read(f"ref/{target}/{m}-admission.json")["details"]
        for a,b in zip(rows[:17],saved):
            assert abs(a["early"]-b["before"]) < 1e-10 and abs(a["late"]-b["after"]) < 1e-10
    return dict(shape=shape, electric=electric, target=target, method=m, high=hi,
                early=early, worst=worst, foil=rows[worst]["peak"], low=low,
                training_floor=bound, gap=hi-low, guarded_gap=hi-max(low,bound), rows=rows)


def results():
    for target, other in [("C12","C11"),("C11","C12")]:
        for m in "DA":
            yield calculate(m,target,target,target)
            yield calculate(m,target,other,other)
            if m == "D":
                yield calculate(m,target,other,target)
                yield calculate(m,target,target,other)


def recorded(predictions):
    """Match both directions to the original models and receiver inputs."""
    from .packet_project_reader import observation
    from .common_temporal_comparison import measure, packet
    report = {}
    for case in predictions:
        m, src, dest = case["method"], case["shape"], case["target"]
        if src == dest or src != case["electric"]:
            continue
        name = f"{m}-{src}-{dest}"
        folder = Path(name)
        task = folder.with_suffix(".json")
        job = read(task)
        source = read(f"ref/{src}/{m}-train.json")
        goal = read(f"ref/{dest}/{m}-train.json")
        assert job["inputs"] == [goal["target"], *goal["calibration"]]
        assert job["target"] == source["target"] and job["calibration"] == source["calibration"]
        assert job["robust"] and not job["train"] and job["binary"] == read(f"ref/C12/{m}-train.json")["binary"]
        traces, model, _, graph = observation(folder, task)
        assert len(traces) == 17 and model == read(f"ref/{src}/{m}-model.json")
        values = [measure(t, packet(tuple(v)), graph, model["threshold"])
                  for t,v in zip(traces, job["inputs"])]
        # A spiking trace does not establish a silent potential maximum.
        assert not any(v["spikes"] for v in values), name
        delta = max(max(abs(v["before"]-p["early"]), abs(v["after"]-p["late"]))
                    for v,p in zip(values,case["rows"]))
        assert delta < 1e-10
        high = values[0]["after"]
        early = values[0]["before"]
        foil = max(max(v["before"],v["after"]) for v in values[1:])
        report[name] = dict(graph=graph, peak_difference=delta, high=high, early=early, foil=foil,
                            gap=high-max(early,foil), windows=values)
    assert len(report) == 4
    return report


if __name__ == "__main__":
    import sys
    if not __debug__:
        raise RuntimeError("Run without -O to keep all audit checks active")
    if len(sys.argv) == 1:
        data = list(results())
    elif sys.argv[1:] == ["--recorded"]:
        data = recorded(read("predictions.json"))
    else:
        raise SystemExit("use no arguments or --recorded")
    print(json.dumps(data, allow_nan=False, sort_keys=True))

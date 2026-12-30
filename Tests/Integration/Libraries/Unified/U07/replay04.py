"""Reproduce the retention decision from recorded terminal and somatic activity."""
import csv
import json
from pathlib import Path
import sys
from study import read
from families import examples, trials
from active import submit
from removal import evidence, decide, ROLES, EPISODES


def first_responses(folder, seq):
    ticks = {k:-1 for k, _, _ in seq}
    with (folder/"trace.tsv").open() as f:
        rows = csv.reader(f, delimiter="\t")
        next(rows)
        for k, t, v, out in rows:
            if ticks[k] < 0 and float(out) > .5:
                ticks[k] = int(t)
    return ticks


def main(action, group):
    dst = Path("work", "native-"+group)
    if action == "prepare":
        dst.mkdir()
    count, checks, gates = 0, 0, 0
    for i, tag, task in examples(group):
        if i != 1:
            break
        for src, item in read(group, i, tag).items():
            _, _, train, test = trials(task, src)
            seq = [(k, item["theta"], x) for k,(x,y) in train.items()]
            seq += [("fire"+k, item["theta"], x) for k,(x,y) in test.items()]
            for name in ("stay", "cut"):
                g = item["parent"] if name=="cut" else (item["parent"][0],item["op"])
                key = "01-"+tag+"-"+src+"-"+name
                n, waves = submit(action, dst, key, g, seq)
                count += n
                if tag == "repeat06":
                    n, _ = submit(action, dst, key+"-cold", g, seq[:2]+seq[-2:])
                    count += n
                if not waves:
                    continue
                ticks = first_responses(dst/key, seq)
                for role in ROLES:
                    r = item["roles"][role]
                    _, _, teach, held = trials(task, src, role=="together")
                    mapped = {k:"both" if role=="together" and k=="new" else k for k in teach}
                    assert all(train[mapped[k]] == teach[k] for k in teach)
                    assert all(test[k] == held[k] for k in held)
                    assert all(ticks["fire"+k] == r[name]["test"]["ticks"][k] for k in held)
                    assert all(ticks[mapped[k]] == r[name]["train"]["ticks"][k] for k in teach)
                    if name=="cut":
                        errors = []
                        for k, (lines, y) in teach.items():
                            t, last = ticks[mapped[k]], max((v for a in lines.values() for v in a),default=0)
                            if (y and not last<=t<=last+500) or (not y and t>=0):
                                errors.append(k)
                        assert r["keep"]["global"] == bool(errors)
                        gates += 1
                        continue
                    observations = {}
                    for k in EPISODES:
                        label = mapped[k]
                        extra, peer, spike = waves[label][-1], waves[label][item["op"][1]], ticks[label]
                        observations[k] = dict(extra=extra, peer=peer, spike=spike,
                                               evidence=evidence(extra, peer, spike))
                        checks += 1
                    assert observations == r["signals"]
                    assert dict(**decide(observations), **{"global":r["keep"]["global"]}) == r["keep"]
    if action=="verify":
        (dst/"counts.json").write_text(json.dumps(dict(arrivals=count, episodes=checks, gates=gates))+"\n")


if __name__=="__main__":
    main(*sys.argv[1:])

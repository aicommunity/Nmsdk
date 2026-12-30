"""Paired cold replay; native.py is the unchanged U06 verifier."""
import csv
import json
from pathlib import Path
import sys
from native import process
from families import examples, trials
from study import read
from local import change


def check_trace(folder, graph, seq):
    paths, (kind, slot, donor, delay, _) = graph
    routing = [(p[0],p[4]) for p in paths]
    if kind == "S":
        routing.append((donor,delay))
    with (folder/"arrivals.tsv").open() as f:
        rows = list(csv.reader(f, delimiter="\t"))
    assert rows[0] == ["name","contact","tick"]
    expected, signals = [], {}
    for key, th, data in seq:
        expected += [(key, j, t) for t, j in sorted((t+d, j) for j,(a,d) in enumerate(routing) for t in data[a])]
        signals[key] = [[] for _ in routing]
    real = [(name,int(index),int(tick)) for name,index,tick in rows[1:]]
    assert real == expected, folder
    for name,j,tick in real:
        signals[name][j].append(tick)
    return len(real), signals


def submit(action, folder, key, graph, seq):
    process(action, folder, key, graph, seq)
    if action == "verify":
        return check_trace(folder/key, graph, seq)
    return 0, {}


def main(action, group):
    folder = Path("work", "native-"+group)
    if action == "prepare":
        folder.mkdir()
    wanted = {"part01": ("known","marked","memory","wrong","blind","mistimed","absent"),
              "dev": ("known","memory","mistimed","absent"),
              "part02": ("reference","direct","difference","direction","reward","frozen"),
              "part03": ("known","free","strict","marked","clock","guard")}
    count, checks = 0, 0
    for i, tag, task in examples(group):
        if i != 1:
            break
        if group=="dev" and tag!="repeat06":
            continue
        data = read(group,i,tag)
        for source in ("blank","busy"):
            item = data[source]
            _, _, train, test = trials(task,source)
            seq = [(k,1.,train[k][0]) for k in ("old","new","both")]
            seq += [("fire"+k,item["theta"],x) for k,(x,y) in test.items()]
            seq.append(("center",item["theta"],train["old"][0]))
            seen = set()
            for name in wanted[group]:
                op = item["records"][name]["op"]
                if tuple(op) in seen:
                    continue
                seen.add(tuple(op))
                graph = item["parent"][0], op
                key = "01-"+tag+"-"+source+"-"+name
                n, waves = submit(action,folder,key,graph,seq)
                count += n
                if waves and group in ("dev","part01"):
                    # Replay each vote from recorded OutInCopy rising edges.
                    for j in range(len(graph[0])):
                        x,y = waves["old"][j], waves["new"][j]
                        assert change(x,y) == item["votes"][j]
                        assert change(x,y,item["spike"]) == item["tagged"][j]
                        checks += 2
                if tag == "repeat06" and len(seen)==1:
                    n, _ = submit(action,folder,key+"-cold",graph,seq[:2]+seq[-2:])
                    count += n
    if action == "verify":
        (folder/"counts.json").write_text(json.dumps(dict(arrivals=count,votes=checks))+"\n")


if __name__ == "__main__":
    main(*sys.argv[1:])

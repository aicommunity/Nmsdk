"""On M40 only, set the threshold from a round-trip native double."""
from pathlib import Path
import math
import sys
import csv


def rows(name):
    with Path("work/native-"+name,"probe/trace.tsv").open() as f:
        return list(csv.DictReader(f,delimiter="\t"))


def check(action):
    v=float(rows("pulse")[47]["v"])
    limits={"below":math.nextafter(v,0.),"equal":v,"above":math.nextafter(v,1.)}
    root=Path("work/native-equal")
    if action=="prepare":
        root.mkdir()
        lines=Path("work/native-pulse/probe.txt").read_text().splitlines()[:3]
        lines.extend(f"{k} {x!r} 1 30" for k,x in limits.items())
        (root/"probe.txt").write_text("\n".join(lines)+"\n")
        return
    assert action=="verify"
    data=rows("equal")
    for k,th in limits.items():
        subset=[r for r in data if r["name"]==k]
        assert len(subset)==1600 and float(subset[47]["v"])==v
        first=next(int(r["tick"]) for r in subset if float(r["out"])>0)
        assert first==(48 if k=="above" else 47)
        print(k,th,first)


if __name__=="__main__":
    check(sys.argv[1])

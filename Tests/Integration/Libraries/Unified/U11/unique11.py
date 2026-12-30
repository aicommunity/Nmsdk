"""Count distinct output designs in known-trigger arms after opening each set."""
from cases11 import readcases
from study10 import read
from scores import paired
import sys


def report(g):
    unique={}
    inputs=set()
    designs=set()
    for t in readcases(g):
        r=read(g,t["i"])
        key=(t["first"],t["bias"] if r["rule"]==2 else 0)
        inputs.add(key+(t["offset"],))
        graph=tuple(tuple(tuple(line) for line in group) for group in r["model"]["net"])
        designs.add(graph)
        v=tuple(all(row["scores"][k]["ok"] for row in r["rows"] if row["group"]=="inside")
                for k in ("events","nearest","copy","formula"))
        if key in unique:
            assert unique[key]==(graph,v)
        else:
            unique[key]=(graph,v)
    results=[x[1] for x in unique.values()]
    print(g,len(inputs),len(unique),len(designs),[sum(c) for c in zip(*results)])
    x,y,z,q=zip(*results)
    print(paired(x,y),paired(x,z),paired(x,q))


if __name__=="__main__":
    report(sys.argv[1])

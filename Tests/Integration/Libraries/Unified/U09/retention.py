"""Audit individual outcomes, rollback and peak proposed size after the main run."""
from report import read_all


def main():
    rows=read_all("part01")
    for name in rows[0]["log"][0]:
        total=0
        print(name)
        for j in range(4):
            states=[r["log"][j][name] for r in rows]
            correct=sum(v["ok"] for s in states for v in s["check"].values())
            count=sum(len(s["check"]) for s in states)
            peaks=[(sum(len(m["paths"]) for m in s["proposal"]),
                    sum(p[-1] for m in s["proposal"] for p in m["paths"])) for s in states]
            print(j+1,correct,count,max(k for k,l in peaks),max(l for k,l in peaks))
            total+=sum(s["cost"] for s in states)
            for r,s in zip(rows,states,strict=True):
                if not s["accepted"]:
                    assert j>0
                    before=r["log"][j-1][name]
                    assert s["models"]==before["models"]
                    assert all(s["check"][k]==v for k,v in before["check"].items())
                if name=="union" and j==3:
                    assert s["proposal"][0]["paths"]==s["proposal"][1]["paths"]
        print("calibration",total)


if __name__=="__main__":
    main()

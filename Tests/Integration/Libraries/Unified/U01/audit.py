"""U01: post-registration audit of the signal actually read by the synapse."""
from pathlib import Path
import json
import math
import sys
import os
from verify import rows, digest

def audit():
    if not __debug__ or os.uname().nodename != "M40":
        raise RuntimeError("Run on the registered server, assertions enabled")
    folders=[Path("raw")/name for name in sys.argv[1:]]
    assert len(folders)>=2 and len(set(d.resolve() for d in folders))==len(folders)
    cases=json.loads(Path("protocol/cases.json").read_text())
    for d in folders:
        logs=[s.split() for s in (Path("logs")/(d.name+".log")).read_text().splitlines()]
        assert logs[-1]==["complete",str(len(cases))]
        assert [x[0] for x in logs[:-1]]==list(cases)
        assert all(x[1]=="0" for x in logs[:-1])
        meta=json.loads((d/"manifest.json").read_text())
        assert meta["frozen"]==digest(Path("protocol/frozen.sha256"))
        assert meta["cases"]==list(cases) and meta["host"]==os.uname().nodename
    times={}
    highs={}
    all_values=0
    peak_error=0.
    retained_tail={}
    exact=0
    count_edges=0
    count_inputs=0
    for name,c in cases.items():
        last=folders[-1]
        for suffix in [".trace.csv",".matrix.csv"]:
            assert len({digest(d/(name+suffix)) for d in folders})==1,(name,suffix)
        series=rows(last/(name+".trace.csv"))
        f=len(c["samples"][0])
        hz=c["hz"]
        width=hz//1000
        lines=[[] for _ in range(f)]
        for row in series:
            lines[int(row["line"])-1].append(int(row["level"]))
        rise=[[t for t,x in enumerate(v) if x and (t==0 or not v[t-1])] for v in lines]
        highs[name]=rise
        if c["legacy"]>=0:
            continue
        assert digest(last/(name+".read.csv"))==digest(folders[-2]/(name+".read.csv"))
        y=rows(last/(name+".read.csv"))
        assert len(y)==c["ticks"]*f
        p=[0.]*f
        maximum=0.
        ended=[]
        for i,(row,read) in enumerate(zip(series,y,strict=True)):
            t,j=divmod(i,f)
            assert (int(read["tick"]),int(read["line"]))==(t,j+1)
            assert float(read["read"])==float(row["level"])==float(row["synapse"])
            u=int(any(t-width<edge<=t for edge in rise[j]))
            p[j]+=(u-p[j])/width
            v=float(read["pre"])
            assert math.isfinite(v) and abs(p[j]-v)<=1.e-12,(name,t,j,p[j],v)
            maximum=max(maximum,abs(p[j]-v))
            # Independently count the completed, possibly delayed launches on the current line.
            k=int(row["iteration"])
            active_start=c["starts"][k]
            first=active_start+int(k>0)
            done=0
            for rel in c["samples"][k][j]:
                start=max(first,active_start+rel)
                first=start+width
                done+=int(first<=t)
            assert int(row["next"])==done,(name,t,j,"next",done,row["next"])
            if j==0 and int(row["state"])==0:
                ended.append(t)
        last_start=c["starts"][-1]
        latest=max((v for line in c["samples"][-1] for v in line),default=None)
        nominal=last_start+(0 if latest is None else latest+width)+c["gap"]
        stop=max(nominal,max((t+1 for line in lines for t,x in enumerate(line) if x),default=0))
        assert ended==list(range(stop,c["ticks"])),(name,stop,ended[:2])
        times[name]=stop
        if c["horizon"]<c["ticks"]:
            retained_tail[name]=[sum(line[c["horizon"]:]) for line in lines]
        all_values+=len(y)
        peak_error=max(peak_error,maximum)
        wanted=sum(len(col) for sample in c["samples"] for col in sample)
        seen=sum(map(len,rise))
        count_inputs+=wanted
        count_edges+=seen
        if c["category"]=="exact":
            assert wanted==seen
            exact+=1
    assert retained_tail["edges"]==[19,0,19,0]
    assert highs["iris_source_00"]==highs["iris_source_02"]==highs["iris_grid"]
    def delta(a,b):
        return [[x-y for x,y in zip(l1,l2,strict=True)]
                for l1,l2 in zip(highs[a], highs[b],strict=True)]
    diff_stream=delta("stream_zero","stream_flat")
    diff_iris=delta("iris_direct","iris_source_00")
    assert diff_stream==[[0,0,1],[0,1,0]]
    assert diff_iris==[[0],[0],[0],[0],[-1]]
    print(json.dumps(dict(runs=len(folders),processes=len(cases)*len(folders),cases=len(cases),
        matrix_cases=len(times),ordinary_matrix_cases=exact,
        values_per_pass=all_values,peak_error=peak_error,stop_ticks=times,tail=retained_tail,
        matrix_input_events=count_inputs,matrix_observed_rising_edges=count_edges,
        stream_delta=diff_stream,iris_delta=diff_iris),indent=2))
if __name__=="__main__":
    audit()

"""Independent, tick-wise U01 checks. Use server-side raw traces only."""
import csv
import hashlib
import json
import math
from pathlib import Path
import sys
import os

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))

def spans(levels):
    pairs=[]
    start=None
    for t,level in enumerate(levels+[0]):
        if level and start is None:
            start=t
        elif not level and start is not None:
            pairs.append([start,t-start])
            start=None
    return pairs

def check(name,c,folder):
    hz=c["hz"]
    width=hz//1000
    source=c["legacy"]>=0
    samples=c["samples"]
    f=len(samples[0])
    count=c["ticks"]
    expected=[[] for _ in range(f)]
    actual=[[] for _ in range(f)]
    native_starts=[[] for _ in range(f)]
    requested=[[] for _ in range(f)]
    observed_words=0
    differences=0
    max_error=0.
    info=rows(folder/(name+".matrix.csv"))
    trace=rows(folder/(name+".trace.csv"))
    assert len(trace)==count*f
    slots=max(1,max(len(v) for sample in samples for v in sample))
    assert len(info)==len(samples)*f*slots
    flat=iter(c.get("absolute_seconds",[]))
    for ix,(s,origin) in enumerate(zip(samples,c["starts"],strict=True)):
        for j,line in enumerate(s):
            t=0.
            previous=None
            for k in range(slots):
                rec=info[(ix*f+j)*slots+k]
                assert (int(rec["sample"]),int(rec["line"]),int(rec["slot"]))==(ix,j+1,k)
                delta=float(rec["interval_s"])
                if k>=len(line):
                    assert delta == -1.
                    continue
                assert delta>=0 and math.isfinite(delta)
                t+=delta
                if source:
                    delay=c["delays"][j]
                    if c["legacy"]==2:
                        delay=math.floor(10000*delay+.5)/10000
                    target=.1+delay
                elif "absolute_seconds" in c:
                    target=next(flat)
                else:
                    target=line[k]/hz
                max_error=max(max_error,abs(target-t))
                assert max_error<=1.e-12,(name,j,k,target,t)
                tick=line[k]
                requested[j].append(origin+tick)
                if source:
                    # NNeuronLearner uses a direct double-time comparison.
                    predicted=next(step for step in range(count) if (step*(1000000//hz))/1e6 >= target)
                    assert predicted==tick,(name,j,predicted,tick)
                else:
                    predicted=math.ceil((target-1e-12)*hz)
                    assert predicted==tick,(name,j,predicted,tick)
                # Independent forecast for the two diagnostic exceptions.
                first_available = 1 if ix>0 else 0
                if previous is not None:
                    first_available=previous+width
                predicted=max(predicted,first_available)
                previous=predicted
                expected[j].append(origin+predicted)
    assert next(flat,None) is None
    changed=[]
    for i,rec in enumerate(trace):
        tick,j=divmod(i,f)
        assert int(rec["tick"])==tick and int(rec["line"])==j+1
        assert int(rec["usec"])==tick*(1000000//hz)
        val=float(rec["level"])
        assert val in (0.,1.),(name,tick,j,val)
        actual[j].append(int(val))
        if not source:
            assert float(rec["synapse"])==val,(name,tick,j,"receptor")
            observed_words+=1
            assert int(rec["before"])==1
            active=max(i for i,t in enumerate(c["starts"]) if t<=tick)
            assert int(rec["iteration"])==active and int(rec["label"])==active+1,(name,tick,rec)
            assert abs(float(rec["start_s"])-c["starts"][active]/hz)<1e-12
            if j==0 and (not changed or int(rec["state"])!=changed[-1][1]):
                changed.append([tick,int(rec["state"])])
            if abs(float(rec["end_s"])-(tick+width)/hz)<1e-12:
                native_starts[j].append(tick)
    if not source:
        assert native_starts==expected,(name,native_starts,expected)
        assert changed[-1][1]==0,(name,changed)
    edges=[]
    for j in range(f):
        measured=spans(actual[j])
        edges.append(measured)
        def waveform(onsets):
            levels=[0]*count
            for onset in onsets:
                assert 0<=onset and onset+width<count
                levels[onset:onset+width]=[1]*width
            return levels
        anticipated=waveform(expected[j])
        nominal=waveform(requested[j])
        assert actual[j]==anticipated,(name,j,"prediction",spans(anticipated),"observed",measured)
        differences+=sum(x!=y for x,y in zip(actual[j],nominal))
        if c["category"] in ("exact","source"):
            assert measured==[[t,width] for t in requested[j]],(name,j,measured)
    return dict(case=name,category=c["category"],lines=f,samples=len(samples),ticks=count,
                input_events=sum(map(len,requested)),measured_edges=sum(map(len,edges)),
                observed_synapse_values=observed_words,levels_changed_vs_nominal=differences,
                max_roundtrip_s=max_error,requested=requested,scheduled=expected,
                measured=edges,states=changed)

def main():
    if not __debug__ or os.uname().nodename!="M40":
        raise RuntimeError("Run on the registered server, assertions enabled")
    p=Path("protocol")
    cases=json.loads((p/"cases.json").read_text())
    dirs=[Path("raw")/n for n in sys.argv[1:3]]
    target=Path(sys.argv[3])
    target.mkdir()
    files={}
    manifest=[json.loads((d/"manifest.json").read_text()) for d in dirs]
    for key in ["exe","ini","host","cases","frozen"]:
        assert manifest[0][key]==manifest[1][key]
    assert manifest[0]["frozen"]==digest(p/"frozen.sha256")
    assert manifest[0]["cases"]==list(cases)
    assert dirs[0].resolve()!=dirs[1].resolve()
    summary=[]
    for name,c in cases.items():
        for suffix in [".trace.csv",".matrix.csv"]:
            pair=[d/(name+suffix) for d in dirs]
            assert digest(pair[0])==digest(pair[1]),pair
            for path in pair:
                files[str(path)]=digest(path)
        r=check(name,c,dirs[0])
        summary.append(r)
        print(name,r["input_events"],r["measured_edges"],r["levels_changed_vs_nominal"],flush=True)
    by_name={r["case"]:r for r in summary}
    assert by_name["iris_grid"]["measured"]==by_name["iris_source_02"]["measured"]
    assert by_name["stream_flat"]["requested"]==by_name["stream_zero"]["requested"]
    waves=rows(p/"waves51.csv")
    first_potentials=[next(float(row["t_ms"]) for row in waves if float(row["before"+str(i)])!=0) for i in range(1,6)]
    report=dict(cases=summary,files=files,first_nonzero_membrane_ms=first_potentials)
    (target/"summary.json").write_text(json.dumps(report,indent=2)+"\n")
    with (target/"summary.csv").open("x",newline="") as file:
        fields=list(summary[0])[:9]
        writer=csv.DictWriter(file,fieldnames=fields,extrasaction="ignore")
        writer.writeheader()
        writer.writerows(summary)
    for k in ["input_events","measured_edges","observed_synapse_values","levels_changed_vs_nominal"]:
        print(k,sum(r[k] for r in summary))
    print("first non-zero historical potentials (ms)",first_potentials)
    print("maximum reconstruction error (s)",max(r["max_roundtrip_s"] for r in summary))
    print("complete",len(summary),"paired runs",len(files),"files")
if __name__=="__main__":
    main()

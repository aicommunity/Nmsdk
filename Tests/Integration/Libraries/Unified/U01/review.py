"""Independent U01 trace review. Read the recorded files directly from the archive."""
import csv
import hashlib
import io
import itertools
import json
import math
import os
from pathlib import Path
import sys
import tarfile

if not __debug__ or os.uname().nodename != "Elder-1":
    raise RuntimeError("The U01 independent review belongs on the designated server.")
archive=Path(sys.argv[1])
def spans(signal):
    offset=0
    answer=[]
    for high,group in itertools.groupby(signal):
        size=sum(1 for _ in group)
        if high:
            answer.append([offset,size])
        offset+=size
    return answer

with tarfile.open(archive,mode="r:gz") as tar:
    # Sequential read and hash check. Do not execute code from the package.
    payload={}
    for entry in tar:
        if entry.isfile() and entry.name.endswith((".csv",".log",".json",".sha256")):
            payload[entry.name]=tar.extractfile(entry).read()
    cases=json.loads(payload["protocol/cases.json"])
    assert len(cases)==23
    observed={}
    counts=[0,0]
    max_residual=0.
    discrepancies=[]
    checked=0
    for name,obj in cases.items():
        def table(suffix,indices):
            versions=[payload["raw/series%02d/%s.%s.csv"%(index,name,suffix)] for index in indices]
            assert len(set(versions))==1,(name,suffix)
            return list(csv.DictReader(io.StringIO(versions[0].decode())))
        trace=table("trace",[1,2,3,4])
        matrix=table("matrix",[1,2,3,4])
        matrix_mode=obj["legacy"]<0
        if matrix_mode:
            internal=table("read",[3,4])
        n=len(obj["samples"][0])
        width=obj["hz"]//1000
        observed[name]=[]
        assert len(trace)==obj["ticks"]*n
        ordering=sorted(trace,key=lambda row:(int(row["line"]),int(row["tick"])))
        for j in range(n):
            line=ordering[j*obj["ticks"]:(j+1)*obj["ticks"]]
            assert all(int(x["tick"])==i and int(x["line"])==j+1 and
                       int(x["usec"])*obj["hz"]==i*1000000 for i,x in enumerate(line))
            signal=[int(x["level"]) for x in line]
            assert set(signal)<={0,1}
            measured=spans(signal)
            observed[name].append(measured)
            if not matrix_mode:
                continue
            nominal=[[b+t,width] for b,s in zip(obj["starts"],obj["samples"]) for t in s[j]]
            if nominal!=measured:
                discrepancies.append([name,j+1,nominal,measured])
            counts[0]+=len(nominal)
            counts[1]+=len(measured)
            # Recover effective binary excitation from the measured state, without
            # integrating the forward neuron equation or using predicted trigger times.
            prev=0.
            recovered=[]
            for row,rec in zip(line,internal[j::n],strict=True):
                assert row["tick"]==rec["tick"] and row["line"]==rec["line"]
                assert float(row["synapse"])==float(rec["read"])==float(row["level"])
                p=float(rec["pre"])
                u=width*p-(width-1)*prev
                assert math.isfinite(u) and round(u) in (0,1)
                max_residual=max(max_residual,abs(u-round(u)))
                recovered.append(round(u))
                prev=p
                checked+=1
            assert spans(recovered)==[[t,width] for t,w in measured],(name,j)
    assert max_residual<1e-12
    assert {d[0] for d in discrepancies}=={"spacing_00","spacing_19","spacing_20",
          "stream_zero","boundary_equal","restart_21","restart_22"}
    assert counts==[224,220] and checked==32830
    assert observed["iris_source_00"]==observed["iris_source_02"]==observed["iris_grid"]
    assert observed["iris_grid"][-1]==[[601,2]] and observed["iris_direct"][-1]==[[600,2]]
    assert observed["packet_R03"]==[[[20,20],[118,20],[288,20],[520,20]]]
    for i in [1,2,3,4]:
        result=payload["logs/series%02d.log"%i].decode().splitlines()
        assert result[-1]=="complete 23" and len(result)==24
        assert all(line.split()[1]=="0" for line in result[:-1])
    print(json.dumps(dict(server=os.uname().nodename,archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
        source_observations=observed,checked=checked,maximum_residual=max_residual,counts=counts,
        departures=discrepancies),indent=2))

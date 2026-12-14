"""Trace forward and return timing separately at the diagnostic N05 point."""
from native_edges import prepare_case
from recurrent_frame import protocol,capture,check_input,exe,checksum,table,root,digest
import numpy as np
from pathlib import Path
import sys,json,csv,gzip

base,previous=map(lambda x:Path(x).resolve(),sys.argv[1:3])
prefix='Results/2015/'
folder=root/prefix
assert b'NMSDK_EDUCATION_STEPS' in exe.read_bytes()
sha=digest(exe)
cases=[]
for hz in (8000,16000,32000):
    for k in (0,1):
        b,expected=json.loads((previous/f'{hz}-{k}-1/verified.json').read_text())
        assert (b['motor_ksi'],b['return_ksi'],b['stop_s'])==(.4,.2*k,2.)
        with np.load(previous/f'{hz}-{k}.npz') as data:original=dict(data)
        assert checksum(original)==expected
        for mode in (['control','forward','both','mean'] if k else ['control','forward','mean']):
            key=f'{hz}-{k}-{mode}'
            cases.append((hz,k,mode,key))
            for rep in [1,2]:
                d=base/f'{key}-{rep}'
                marker=d/'stamp.json'
                if marker.exists():
                    stamp=json.loads(marker.read_text())
                    assert stamp[:4]==[sha,digest(d/'Model_00.xml'),digest(d/'Parameters_00.xml'),digest(d/'trace.tsv')]
                    if rep==1:
                        with np.load(base/(key+'.npz')) as z:assert checksum(dict(z))==stamp[4]
                else:
                    if d.exists():raise FileExistsError(d)
                    prepare_case(d,b,hz,mode)
                    raw=capture(exe,d,2*hz,in_memory=True)
                    assert check_input(raw,b,hz)==93 and set(raw)==set(original)
                    changed=sorted(n for n in raw if not np.array_equal(raw[n],original[n]))
                    assert bool(changed)==(mode!='control'),changed
                    assert all(n.startswith(('NMotor.','NRenshaw.')) for n in changed)
                    if not k:assert all(n.startswith('NRenshaw.') for n in changed)
                    stamp=[sha,digest(d/'Model_00.xml'),digest(d/'Parameters_00.xml'),digest(d/'trace.tsv'),checksum(raw),changed]
                    if rep==1:np.savez_compressed(base/(key+'.npz'),**raw)
                    marker.write_text(json.dumps(stamp))
                    print(key,rep,flush=True)
                if rep==1:first=stamp
                assert stamp==first

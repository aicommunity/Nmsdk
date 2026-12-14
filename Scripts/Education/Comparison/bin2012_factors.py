"""Separate order of delivery, integration method and intra-step switching in N03."""
from bin2012_core import extract
from bin2012_n03 import settings,out,measured,interval,cpp
from bin2012_n03_results import reference
from n03_ratio import read_rows
from pathlib import Path
import numpy as np
import subprocess as sp
import hashlib,sys,csv,zipfile

def compile_drivers(base):
    extract(base)
    code=[]
    for cap,case in zip((1,100),settings()['cases']):
        code.append(f'if(cap=={cap})'+'{')
        for k,v in {**{k:case[k] for k in ('Ns','Nd','Nsyn','Mode','Gain')},**case['properties']}.items():
            assert k.isidentifier() and isinstance(v,(int,float))
            code.append(f'    p.{k}={str(v).lower()};')
        code.append('}')
    (base/'n03_parameters.inc').write_text('\n'.join(code)+'\n',encoding='ascii')
    sp.run(['cl','/nologo','/EHsc','/std:c++17','/O2','/fp:precise','/utf-8','/I.',
            str(Path(__file__).with_suffix('.cpp').resolve())],cwd=base,check=True)


def run(base,archive):
    cfg=settings()
    dest=out/'Factors'
    dest.mkdir(exist_ok=True)
    records,events,checks=[],[],[]
    verified={(int(r['nF']),int(r['Hz'])):r['adapter_sha256']
              for r in read_rows(out/'Verification.csv') if r['feedback']=='1.7'}
    def save(name,head,rows):
        with (dest/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            csv.writer(f,lineterminator='\n').writerows([head.split(),*rows])
    with zipfile.ZipFile(base/'Factors.zip','x',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
        for cap,(ref,tm,ym) in reference(archive):
            for hz in cfg['adapter_Hz'][:6]:
                t=np.arange(10*hz)/hz+1/hz
                expected=np.interp(t,tm,ym)
                for tag in ['H00','H10','H01','H11','E0','E1','R0','R1']:
                    path=base/'signal.bin'
                    if tag.startswith('H'):
                        mask=int(tag[1])+2*int(tag[2])
                        cmd=[base/'bin2012_core.exe','n03',str(hz),{1:'1e-9',100:'1e-7'}[cap],'1.7',path,str(mask)]
                    else:
                        cmd=[base/'bin2012_factors.exe',str(hz),str(cap),str(int(tag[0]=='E')),tag[1],path]
                    def once():
                        sp.run(cmd,check=True)
                        return hashlib.sha256(path.read_bytes()).hexdigest()
                    h=once()
                    assert once()==h
                    a=np.fromfile(path,dtype='<f8').reshape((len(t),3))
                    assert np.isfinite(a).all()
                    level,interior,v=a.T
                    if tag[0]=='H':
                        spikes,_=measured(t,level)
                        if tag=='H00':
                            assert h==verified[cap,hz]
                            dend=v.copy()
                            start=spikes[0]
                        else:
                            assert np.array_equal(v,dend)
                            if tag=='H01':assert spikes[0]==start
                    else:
                        idx=interior>=0
                        spikes=t[idx]-1/hz+interior[idx]
                        if tag=='R1' and hz in cfg['console_Hz']:
                            on,grid,y=dict(cpp(cap,hz))['NArticleNeuron']
                            assert np.array_equal(y,v) and np.array_equal(on,grid[idx]-1/hz+interior[idx])
                    name=f'{cap}-{hz}-{tag}.bin'
                    z.write(path,name)
                    checks.append([cap,hz,tag,name,h,tag=='H00' or tag=='R1' and hz in cfg['console_Hz']])
                    delta=(spikes-ref)*1000 if len(ref)==len(spikes) else None
                    first=(spikes[0]-ref[0])*1000
                    peak=v.max()-ym.max()
                    freq=(interval(spikes)/interval(ref)-1)*100
                    ok=delta is not None and abs(first)<=.25 and abs(peak)<=.0005 and abs(freq)<=1.
                    exact=delta is not None and abs(delta).max()<=.25
                    records.append([cap,hz,tag,len(ref),len(spikes),first,(spikes[-1]-ref[-1])*1000,
                                    freq,peak,abs(v-expected).max(),abs(delta).max() if delta is not None else None,ok,exact])
                    for rank,s in enumerate(spikes):
                        events.append([cap,hz,tag,rank+1,s,delta[rank] if delta is not None else None])
                print(cap,hz,[r[4] for r in records[-8:]],flush=True)
    with zipfile.ZipFile(base/'Factors.zip') as z:
        assert len(checks)==len(z.namelist())==96
        for row in checks:assert hashlib.sha256(z.read(row[3])).hexdigest()==row[4]
    save('Comparison','nF Hz series ref_count count first_ms last_ms frequency_pct peak_au max_abs_au max_event_ms standard all_events',records)
    save('Events','nF Hz series rank s error_ms',events)
    save('Repeat','nF Hz series file both_runs_sha256 prior_checked',checks)

if __name__=='__main__':run(*map(Path,sys.argv[1:]))

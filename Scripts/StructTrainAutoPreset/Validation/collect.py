"""Verify every run and retain the evidence independently of the ephemeral run tree."""
from pathlib import Path
import json,csv,shutil,hashlib,sys,zipfile,statistics
from metrics import work,keys,graphs,trace,peaks,metrics,identical,verify,rows,shape
from run_matrix import sha
from configs import dest,base

out=Path('Reports/StructTrainAutoPreset/Validation')
def save(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf8')
def table(p,data):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)

def collect(label):
    src=work/label
    folder=out/label
    folder.mkdir(exist_ok=True,parents=True)
    records=[];channels=[];iters=[];stocks=[];hashes={}
    unit=peaks(src/'22-B-unit')[1]['a'][0]
    def retain(p):
        for f in p.iterdir():
            if f.suffix not in ('.csv','.json'):continue
            name=p.name+'/'+f.name
            hashes[name]=sha(f)
            if hashes[name] in seen:
                duplicate[name]=seen[hashes[name]]
            else:
                arc.write(f,name)
                seen[hashes[name]]=name
    seen={};duplicate={}
    with zipfile.ZipFile(folder/'observations.zip','w',zipfile.ZIP_DEFLATED,compresslevel=7) as arc:
        retain(src/'22-B-unit')
        for k in keys:
            verify(label,k)
            for mode in 'ABC':
                stock=src/f'{k}-{mode}-1-stock'
                meta=json.loads((stock/'result.json').read_text())
                stocks.append({a:meta[a] for a in ('key','mode','seconds','wall','need','threshold','d','s')}|{'model_sha256':sha(stock/'Model_00.xml')})
                retain(stock)
                for rep in range(1,4):
                    p=src/f'{k}-{mode}-{rep}'
                    retain(p)
                    g=graphs(p)
                    r=metrics(p,unit)
                    if mode=='C':assert identical(g[0],graphs(src/f'{k}-B-{rep}')[0])
                    assert r['inputs']==meta['inputs']
                    if rep==1: first=r
                    r['repeat_equal']=all(r.get(a)==first.get(a) for a in ('initial','final','iterations','train_s','neutral','working','target','tau_s','state'))
                    r['unit_amp']=unit
                    records.append(r)
                    rec=rows(p/'recommend.csv')
                    for j in range(5):
                        start=next(x for x in g[0] if x[0]==j+1 and x[1]==r['initial']['D'][j])
                        last=next(x for x in g[1] if x[0]==j+1 and x[1]==r['final']['D'][j])
                        v=rec[j] if rec else [None]*17
                        ch=dict(version=label,key=k,mode=mode,rep=rep,input=j+1,proposed_D=v[7],proposed_S=v[9],proposed_T=v[8],
                                proposed_R=v[10],proposed_C=v[11],accepted=v[15],clamped=v[16],start_D=start[2],start_S=start[3],
                                start_R=start[5],start_C=start[6],end_D=last[2],end_S=last[3],end_R=last[5],end_C=last[6],
                                R_syn=last[9::2],weights=last[10::2],target=last[4])
                        for tag in ('neutral','working'):
                            for field in ('t','a','inputs'):
                                ch[tag+'_'+field]=r[tag][field][j] if tag in r else None
                        ch['min_T'],ch['max_T']=r['tau_s'][j] if 'tau_s' in r else (None,None)
                        ch['edits_D']=r['changesD'][j]
                        ch['edits_S']=r['changesS'][j]
                        channels.append(ch)
                    for it in trace(p):iters.append(dict(version=label,key=k,mode=mode,rep=rep,**it))
        for p in src.glob('22-*-*'):
            if p.name.split('-')[2] not in ('1','2','3','unit') and p.is_dir():retain(p)
        arc.writestr('index.json',json.dumps(dict(sha256=hashes,duplicates=duplicate),indent=2))
    save(folder/'results.json',records)
    table(folder/'dendrites.csv',channels)
    table(folder/'iterations.csv',iters)
    table(folder/'stock.csv',stocks)
    for name in ('version.json','checks.json'):
        shutil.copyfile(src/name,folder/name)
    print(label,len(records),'runs, equal',sum(r['repeat_equal'] for r in records),'limit',sum(r['state']=='limit' for r in records))

if __name__=='__main__':
    for label in sys.argv[1:]:collect(label)

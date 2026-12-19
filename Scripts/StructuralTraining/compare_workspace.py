"""Check matched exports made by study_checks.py on isolated copies."""
from pathlib import Path
import argparse
import hashlib
import json

cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('baseline',type=Path)
cli.add_argument('candidate',type=Path)
cli.add_argument('saved',type=Path)
cli.add_argument('--long',nargs=2,type=Path,metavar=('BASE','CANDIDATE'))
cli.add_argument('--embedded',nargs=2,type=Path,metavar=('BASE','CANDIDATE'))
args=cli.parse_args()

def read(path):
    return json.loads(path.read_bytes())

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def validate(folder):
    assert read(folder/'result.json')['issues']==[], folder
    copies=[read(folder/('roundtrip'+str(i))/'experiment.json') for i in range(3)]
    assert copies[0]==copies[1]==copies[2], folder
    target=copies[0]
    for i,copy in enumerate(copies):
        for name,value in copy['sha256'].items():
            file=folder/('roundtrip'+str(i))/name
            assert digest(file)==value, file
    return target

summary={}
for kind in ('train','steps','check','network','pca'):
    pair=[validate(folder/kind) for folder in (args.baseline,args.candidate)]
    sampling=[]
    for run in pair:
        del run['id']
        # The report includes the generated identifier.
        run['sha256'].pop('report.html',None)
        if kind=='steps':
            # This job resumes for 70 ms on the wall clock, then stops.
            sampling.append(run['study'].pop('modelSeconds'))
    a,b=pair
    if a!=b:
        raise ValueError((kind,[k for k in set(a)|set(b) if a.get(k)!=b.get(k)]))
    summary[kind]={
        'backend':b['backend'],'iterations':len(b['history']),'effective':b['effective'],
        'model_training_s':b['seconds'],'responses':len(b['responses']),
        'files_verified':b['sha256'],'cycles':3,'match':True}
    if sampling:
        summary[kind]['interrupted_wall_clock_ms']=70
        summary[kind]['interrupted_model_s']=sampling
if args.embedded:
    for kind in ('smoke','compare','trainer','spike'):
        pair=[]
        for folder in args.embedded:
            dest=folder/kind/'archive'
            sample=read(dest/'experiment.json')
            for name,value in sample['sha256'].items():
                assert digest(dest/name)==value, dest/name
            sample.pop('id')
            sample['sha256'].pop('report.html',None)
            pair.append(sample)
        a,b=pair
        assert a==b, kind
        summary['embedded-'+kind]={
            'backend':b['backend'],'iterations':len(b['history']),'effective':b['effective'],
            'model_training_s':b['seconds'],'responses':len(b['responses']),
            'files_verified':b['sha256'],'cycles':1,'match':True}
if args.long:
    base,trial=[p/'eremenko-full' for p in args.long]
    a,b=validate(base),validate(trial)
    for record in (a,b):
        del record['id']
        record['sha256'].pop('report.html',None)
    assert a==b, [k for k in a if a[k]!=b.get(k)]
    result={'cycles':3,'match':True,'files_verified':b['sha256'],
            'model_training_s':b['seconds'],'model_total_s':b['study']['modelSeconds']}
    for name in ('training.json','observed.json'):
        assert read(base/name)==read(trial/name)
        result[name]=digest(trial/name)
    epochs=read(trial/'observed.json')
    iterations=read(trial/'training.json')
    assert len(epochs)==14 and len(iterations)==92
    assert all(len(e['bits'])==150 for e in epochs)
    result.update(iterations=iterations,epochs=epochs,responses=sum(len(e['bits']) for e in epochs))
    summary['51-61']=result
for kind,entry in summary.items():
    print(kind,entry.get('responses'),'responses matched')
args.saved.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

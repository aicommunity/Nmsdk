"""D349 and A287. Compare raw signals on two previously opened panels."""
from pathlib import Path
import gzip
import hashlib
import json
import subprocess
import sys
from .compare_c16 import windows, check_replay
from .compare_c17 import replay, check_prediction
from .compare_c18 import axon
from .compare_c21 import output
from .compare_packet_families import native, archived
from .compare_packet_restricted import freeze_lines
from .compare_split import measure_split
from .packet_family_study import require, read, sealed, sha
from .packet_project_reader import ROW
from .predict_first import forecast, METHODS

MANIFESTS={'S25':'7db92b18ec09c49630e67515aedbfa5542741e5186e73aed9519d4b873d83cc1',
           'D341':'73ceb44e98b67620861b3cd326d2c4101ee1197e8bdb2411ae7ae80df66371f2',
           'C14R':'748713e7dc09d5eeb0817b384829d8267be286ef3c8a03f054a8511542aa795e'}
BINARY='867d70539d326aa27a602d8bc4de5bd639da89dbe31ff720b77f55434ae744a7'


def checked_manifest(folder):
    f=folder/'manifest.json'
    require(sha(f)==MANIFESTS[folder.name],'source archive changed')
    return read(f)


def signals(new, key, old, source, archive):
    verified=checked_manifest(archive)
    different=[]
    delta=[0.]*5
    for phase in ('train','part0','part1','part2','cold'):
        projects=[new/(key+'-'+phase),old/(source+'-'+phase)]
        for p in projects:
            u=p/'usage.json'
            if p==projects[1]:
                require(sha(u)==verified[u.relative_to(archive).as_posix()],'source usage')
            meta,=read(u)['raw']
            f=p/'raw'/(meta['name']+'.gz')
            with gzip.open(f,'rb') as stream:
                require(hashlib.sha256(stream.read()).hexdigest()==meta['sha'],'raw checksum')
        count=0
        for i,(a,b) in enumerate(zip(*(windows(p) for p in projects),strict=True)):
            count+=1
            if a==b:continue
            different.append([phase,i])
            for s,t in zip(ROW.iter_unpack(a),ROW.iter_unpack(b),strict=True):
                for j in range(5):delta[j]=max(delta[j],abs(s[j]-t[j]))
        require(count==dict(train=51,cold=1).get(phase,11),'wrong count')
    return dict(different=len(different),first=different[:1],max_delta=delta,windows=85)


def check(root,tmp):
    base=root.parent
    s25=base/'S25'
    verified=checked_manifest(s25)
    require(sha(s25/'summary.json')==verified['summary.json'],'S25 reference')
    results={}
    for task,methods in METHODS.items():
        folder=root/task
        parent=s25/task
        c,d,h=sealed(folder)
        require((c,d,h)==sealed(parent),'same historical panel')
        entry=read(folder/'protocol.json')
        pred=forecast(parent,tmp)
        exp=read(folder/'experiment.json')
        require(pred==read(folder/'prediction.json') and
                entry['forecast']==sha(folder/'prediction.json') and
                entry['parent']==MANIFESTS['S25'] and entry['known_target'] and
                entry['binary']==exp['binary']==BINARY and exp['methods']==methods and
                all(c[k]==entry[k]==exp[k] for k in ('design','sealed')),'protocol')
        require(entry['commits']['sources']=={p.name:sha(p) for p in (root/'fit').glob('Packet*')},
                'implementation')
        old=read(s25/'summary.json')[task]['results']
        record,free,res={},{},{}
        for m in methods:
            r,rows=native(folder,m)
            check_prediction(pred[m],r)
            require([z['ticks'] for z in rows]==[x.ticks for x in d.test],'panel order')
            record[m]=rows
            res[m]=r
            if task=='S25-N':
                free[m]=measure_split(tmp,pred[m],r,rows)
                archive=base/'D341'
                previous,ref=native(archive/task,'D-split')
                earlier=archive/task/'D-split'
                name='D-split'
            else:
                if m=='A-route':
                    free[m]=axon(folder,tmp,m,r,rows,d)
                    text=freeze_lines(folder,m,r,rows)
                    require([list(map(int,t.split()[4:8])) for t in text.splitlines()[1:]]
                            ==r['timing']['test'],'measured transitions')
                    check_replay(rows,subprocess.check_output([tmp/'replay_packet_restricted'],
                                 input=text,text=True,timeout=240))
                    r['timing']['measured_test']=True
                else:
                    free[m]=replay(folder,tmp,m,r,rows)
                archive=base/'C14R'
                name=m[0]
                earlier=archive/'projects'
                previous,ref=archived(parent,name+'-full',d)
            s=signals(folder/m,m,earlier,name,archive)
            s.update(source=name if name=='D-split' else name+'-full',
                     same_threshold=r['threshold']==previous['model']['threshold'],
                     reference_cpu=round(previous['cpu'],6),reference_request=previous['request'],
                     changed_responses=[i for i,(z,w) in enumerate(zip(rows,ref,strict=True))
                                        if z['spikes']!=w['spikes']])
            require(all(z['ticks']==w['ticks'] for z,w in zip(rows,ref,strict=True)),'reference input')
            r['comparison']=s
        path=tmp/task
        path.mkdir()
        output(path,dict.fromkeys(methods,task),res,record,free,next(iter(record.values())))
        results[task]=dict(known_target=True,results=res,design=c['design'],sealed=c['sealed'],
              target=d.target.ticks,previous={m:{k:r.get(k) for k in
              ('observed','error','fp','onsets','cpu','threshold')} for m,r in old.items()})
    return results


if __name__=='__main__':
    print(json.dumps(check(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))

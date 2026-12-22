"""Reconstruct the H cohort from teaching projects, isolated responses and continuous traces."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.search_allocate import seal,manifest,BINARY,read,sha,require,code
from TimeLearner.limits.search_release import authorize
from TimeLearner.limits.search_fit import decision
from TimeLearner.limits.search_probe import validate
from TimeLearner.limits.cycle_read import train,replay
from TimeLearner.limits.cycle_gate import panel,report
from TimeLearner.limits import stream_trial
from TimeLearner.limits.series_read import panel_metrics
from TimeLearner.limits.check_history import categorize
from TimeLearner.limits.areas import table

BOOK='05b76ef8f7a8c92cb260013fc4239d79709164df6382443dbd8f39b95b52c201'


def verify_book(root,snapshots,dispatch,seed):
    require(sha(root/'lock.json')==BOOK and manifest(root)==read(root/'lock.json')['files'],'lock')
    with TemporaryDirectory() as tmp:
        dest=Path(tmp)/'reconstructed'
        seal(dest,root/'registration.json',root/'finalhistory.json',root/'protocol.md',seed)
        require(sha(dest/'lock.json')==BOOK,'cannot reproduce registration')
        issued={}
        for g in range(1,6):
            sub='b'+str(g)
            authorize(snapshots,root,BOOK,list(range(4*g-3,4*g+1)),Path(tmp)/sub)
            paths=manifest(dispatch/sub)
            receipt=read(dispatch/sub/'issued.json')
            paths.pop('issued.json')
            require(paths==manifest(Path(tmp)/sub),'changed dispatch')
            for n,pair in receipt.items():
                require([paths[n+'/'+k+'.json'] for k in ('tasks','release')]==pair,'receipt')
                d=read(dispatch/sub/n/'release.json')
                require(not issued.keys()&d.keys(),'duplicate release')
                issued.update(d)
        return issued


def grid_needed(k):
    return ((k[:3] in ('H01','H02') and k[3:6] in ('AT3','DT3') and
             k.split('-')[1] in ('h_base','h_pair','h_groups')) or
            (k[:6]=='H17AE3' and k.split('-')[1] in ('h_base','h_stem')))


def trials(k,pkt,mode,r,out):
    folder=Path(mode+'-'+k)
    stamp=read(Path(k+'.'+mode+'.done'))
    if mode=='flow2':
        pkt=dict(pkt,seed=pkt['seed']^0x40000000)
    require(stamp['input']==code(pkt) and stamp['seal']==r['binding'] and
            stamp['results']==sha(folder/'results.csv'),'probe binding')
    r[mode+'_wall']=stamp['wall']
    opt=argparse.Namespace(source=Path(k),output=folder,binary_sha=BINARY,jobs=1,exe=None,
                           loader=[],modes=['mixed'],seconds=20,seed=pkt['seed'])
    with redirect_stdout(io.StringIO()):
        rows=panel(opt,pkt['inputs']) if mode=='panel' else stream_trial.measure(opt)
        report(opt,rows)
    require(all(x['graph']==r['graph'] and x['source']==k for x in rows),'wrong graph')
    if mode=='panel':
        q=panel_metrics(rows)
        require(q['n_positive']==(9 if k[4]=='T' else 0) and q['n_negative']==32,'class sizes')
        q['fp_rate']=q['fp']/32
        if q['n_positive']:
            q.update(fn_rate=q['miss']/9,pos_error_rate=q['pos_error']/9)
        else:
            one=[x for x in rows if x['d']==1]
            require(len(one)==2,'missing reserved neighbours')
            q.update(one_tick_fp=sum(x['false'] for x in one))
        r.update(q)
        out['presentations'].extend(rows)
        return
    require(len(rows)==2 and len({x['recording'] for x in rows})==1,'one stream per pair')
    for s in rows:
        policy=s['policy']
        detail=read(folder/'mixed'/(policy+'.json'))
        obs=categorize(folder,k,policy)
        matches=dict(detail['actual']['pairs'])
        for action in ('hit','miss','extra'):
            require(sum(x['kind']==action for x in obs)==s[action],'event count')
        require(sum(x.get('repeat',False) for x in obs)==s['repeat'],'repeat count')
        node=r['node']
        if mode=='flow2' and k.startswith('H02DT3-') and Path('../hstore/adopted12.txt').exists():
            require(node==11,'wrong training node')
            node=12
        s.update(trial=mode,task=k[:3],arm=r['arm'],variant=r['variant'],node=node,
                 on_grey=sum(x.get('grey',False) for x in obs),valid=code(detail['valid']))
        out['streams'].append(s)
        for x in obs:
            require(x['design']==s['design'],'event input')
            event=x['event']
            out['events'].append(dict(x,trial=mode,delay_ms=(matches[event]-event)/20
                                      if event in matches and x['kind']=='hit' else ''))


def examine(item):
    s,a,modes,node,issued,skip_grid=item
    out=defaultdict(list)
    for mode in modes:
        k=s['name']+a+'-'+mode
        proof=decision(s,a,mode)
        require(read(Path(k+'.frozen'))==proof and s['nodes'][a]==node,'changed fit')
        r=train(k,s,a,mode,proof,out)
        out['assignments'].append(r)
        first=out['assignments'][0]
        if mode=='h_fixed':
            require(first['variant']=='h_base','missing parent')
        for metric in ('physical','cpu','wall','search'):
            if metric in r:
                r['total_'+metric]=r[metric]+(first[metric] if mode=='h_fixed' else 0)
            elif mode=='h_fixed' and metric in first:
                r['total_'+metric]=first[metric]
        require((k in issued)==bool(r['admitted']),'wrong admission')
        if not r['admitted']:
            require(not list(Path('.').glob(k+'.*.done')),'unauthorized measurement')
            continue
        row=issued[k]
        require(row['seal']==r['binding'] and row['graph']==r['graph'],'wrong seal')
        pkt=validate(s,a,row['packet'])
        require(code(pkt)==row['identity'],'wrong panel')
        r['panel_id']=row['identity']
        group=(int(k[1:3])-1)//4+1
        transfer=Path(f'../hstore/adoptPanel{group}_{node}.txt')
        r['panel_node']=12 if transfer.exists() else node
        r['midpoint']=(r['low']+r['high'])/2
        r['offset']=r['theta']-r['midpoint']
        r['safety_ppm']=1e6*min(r['theta']-r['low'],r['high']-r['theta'])/r['midpoint']
        require(r['safety_ppm']>=0,'negative margin')
        idx=int(k[1:3])
        modes_requested=['panel']
        if a in ('AT3','DT3') and idx<=4:
            modes_requested.append('flow')
            if idx<=2:
                modes_requested.append('flow2')
        require({p.name for p in Path('.').glob(k+'.*.done')}==
                {k+'.'+m+'.done' for m in modes_requested},'incomplete test list')
        for m in modes_requested:
            trials(k,pkt,m,r,out)
        if grid_needed(k) and not skip_grid:
            require(read(Path('grid')/k/'source.json')['exe']==
                    'bf9927a3dee17a5bd43d7f0adcf33e821f366b87513870b2c00de3f562e8c61c',
                    'map executable')
            info,rows=replay(k,'grid',pkt,BINARY)
            out['maps'].append(dict(source=k,**info))
            out['probes'].extend(rows)
    return dict(out)


def validate_outputs(d):
    require(len(d['assignments'])==124,'assignment count')
    panels={}
    for r in d['assignments']:
        if r['admitted']:
            require(panels.setdefault(r['task'],r['panel_id'])==r['panel_id'],'different controls')
    flows={}
    for s in d['streams']:
        key=s['task'],s['trial'],s['policy']
        identity=s['design'],s['valid'],s['actual']
        require(flows.setdefault(key,identity)==identity,'unmatched inputs or labels')
    for k,(design,_,_) in flows.items():
        if k[1]=='flow2':
            require(flows[k[0],'flow',k[2]][0]!=design,'not a second background')


def audit(args):
    packets=verify_book(args.root,args.snapshots,args.dispatch,args.seed)
    tasks=[]
    for node in [4,11,12,17]:
        for s,a,modes in read(args.root/f'node{node}.json'):
            tasks.append((s,a,modes,node,{k:packets[k] for m in modes
                         for k in [s['name']+a+'-'+m] if k in packets},args.skip_grid))
    require(len({s['name']+a for s,a,*_ in tasks})==len(tasks),'task list')
    expected={s['name']+a+'-'+m for s,a,modes,*_ in tasks for m in modes}
    require(expected=={p.stem for p in Path('.').glob('H*.frozen')},'incomplete or additional stamps')
    combined=defaultdict(list)
    with ProcessPoolExecutor(args.jobs) as pool:
        for record in pool.map(examine,sorted(tasks,key=lambda x:x[0]['name']+x[1])):
            for key,rows in record.items():
                combined[key].extend(rows)
    validate_outputs(combined)
    from TimeLearner.limits.search_compare import analyze
    analyze(combined,read(args.root/'registration.json'))
    args.out.mkdir()
    for name,rows in combined.items():
        if rows:
            table(args.out/(name+'.csv'),rows)
            print(name,len(rows))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('root','snapshots','dispatch','seed','out'):
        p.add_argument(key,type=Path)
    p.add_argument('--jobs',type=int,default=3)
    p.add_argument('--skip-grid',action='store_true')
    audit(p.parse_args())

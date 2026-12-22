"""Reconstruct the physical transfer tables from unmodified open-case recordings."""
import argparse
from contextlib import redirect_stdout
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require
from TimeLearner.packet_project_worker import properties
from TimeLearner.limits import edges,sensitivity,bank_trial,history_probe,stream_trial
from TimeLearner.limits.labelled_reader import verify,design
from TimeLearner.limits.fixed_grid import encode
from TimeLearner.limits.transfer_trial import report
from TimeLearner.limits.areas import table

BINARY = '04b5c16585690614d20bd333caf2954ed3f4ebb353e70d36a85433f2d5578338'
GROUPS = '2cc131b2078d61dab48feeecd641e16c3f007562f58c5e6655c5ae6ab39fadc7'


def replay(name,prefix,reader,**kwargs):
    a = argparse.Namespace(source=Path(name),output=Path(prefix+'-'+name),binary_sha=BINARY,
                           jobs=1,exe=None,loader=[],**kwargs)
    with redirect_stdout(io.StringIO()):
        rows = list(reader(a))
        report(a,rows)
    return rows


def diagnostic(ref,name,fit,model,rows):
    for sample in sorted({x['sample'] for x in rows}):
        r = [x for x in rows if x['sample']==sample and x['silent']]
        data = subprocess.run([ref,*r[0]['ticks'].split()[1:3]],input=encode(fit,model),
                              capture_output=True,text=True,check=True)
        for line in data.stdout.splitlines():
            ratio,kind,e,l,t = line.split()
            y = list(map(float,(e,l,t)))
            err = None
            if kind in ('native','half'):
                key = ('half' if kind=='half' else 'step')+ratio
                x, = [x for x in r if x['trial']==key]
                err = max(abs(a-x[b]) for a,b in zip(y,('early','late','tail')))
                require(err<1e-11,f'peak mismatch {name} {sample} {key} {err}')
            yield dict(source=name,sample=sample,ratio=int(ratio),variant=kind,early=y[0],
                       late=y[1],tail=y[2],relative=max(y)/fit['threshold'],error=err)


def bounds(rows):
    p = min(r['late'] for r in rows if r['sample']!='N')
    n = max(max(r['early'],r['tail'],r['late'] if r['sample']=='N' else 0) for r in rows)
    level = rows[0]['level']
    return dict(P=p,N=n,fixed_ppm=1e6*min(p-level,level-n)/level,best_ppm=1e6*(p-n)/(p+n))


def transfer(out,ref):
    edge,stress,changes,steps,simulation,groups = [],[],[],[],[],[]
    for name in ['g3-D23',*sensitivity.LIMITS]:
        edge.extend(replay(name,'edge1',edges.evaluate))
    for name in sensitivity.LIMITS:
        fit = verify(Path(name))
        model = json.loads(properties(Path(name)/'project')['PacketModel'])
        first = replay(name,'var1',sensitivity.measure,series='initial')
        if fit['rule']=='tolerant':
            first += replay(name,'var2',sensitivity.measure,series='extend')
        ordinary = [x for x in first if x['trial']=='nominal']
        rows = replay(name,'step1',sensitivity.measure,series='step')
        require([x['recording'] for x in ordinary]==[x['recording'] for x in rows
            if x['trial']=='step1' and x['sample']!='center'],'parameter delay mismatch')
        rows += replay(name,'fine2',sensitivity.measure,series='fine')
        changes.extend(rows+first)
        draw = [r for r in first if r['trial'].startswith('draw')]
        missed = {r['trial'] for r in draw if r['sample']=='P' and not r['correct']}
        false = {r['trial'] for r in draw if r['sample']=='N' and not r['correct']}
        stress.append(dict(source=name,draws=len(draw)//2,missed=len(missed),false=len(false),
                           failed=len(missed|false),both=len(missed&false),
                           other=' '.join(r['trial']+'-'+r['sample'] for r in first if not r['silent']
                                     and not r['trial'].startswith('draw') and not r['correct']),
                           **bounds([x for x in ordinary if x['silent']])))
        simulation.extend(diagnostic(ref,name,fit,model,rows))
        for trial in sorted({r['trial'] for r in rows}):
            s = [x for x in rows if x['trial']==trial]
            z = [x for x in s if x['silent']]
            err = []
            for x in z:
                orig, = [v for v in rows if v['sample']==x['sample'] and v['silent'] and v['trial']=='step1']
                err.append(abs(max(x['early'],x['late'],x['tail'])-max(orig['early'],orig['late'],orig['tail']))
                           /fit['threshold'])
            steps.append(dict(source=name,trial=trial,frequency=20000*s[0]['ratio'],max_delta=max(err),
                         failed=' '.join(x['sample'] for x in s if not x['silent'] and not x['correct']),**bounds(z)))
    for case in bank_trial.ASSIGNED:
        a = argparse.Namespace(case=case,output=Path('bank1-'+case),binary_sha=GROUPS,exe=None)
        r = list(bank_trial.experiment(a))
        with redirect_stdout(io.StringIO()):
            report(a,r)
        groups.extend(r)
    for k,v in [('edge',edge),('sensitivity',stress),('trials',changes),('steps',steps),
                ('reference',simulation),('banks',groups)]:
        table(out/(k+'.csv'),v)
        print(k,len(v),flush=True)


def history(out,flows):
    records,summary,streams = [],[],[]
    controls = []
    for arm,old in [('A31','g4-A31'),('A32T','g4-A32T'),('D31T','g4-D31T')]:
        panels=[]
        for name in ['rep5-'+arm,old]:
            folder=Path(name)
            fit=verify(folder)
            task=json.loads((folder/'job.json').read_bytes())
            panels.append(design(task))
            controls.append(dict(source=name,fixed=int(task['calibration'].get('fixed_geometry',False)),
                                 target=' '.join(map(str,fit['target'])),rule=fit['rule'],
                                 admitted=int(fit['success']),windows=fit['windows'],wall_s=fit['wall'],
                                 gap=fit['measurement']['high']-fit['measurement']['low']))
        require(panels[0]==panels[1],'unmatched replication')
    table(out/'replication.csv',controls)
    for name in sensitivity.LIMITS:
        rows = replay(name,'hist1',history_probe.measure,stage='start')
        if name in ('g4-A23','g7-D23T','g8-D27Trc'):
            rows += replay(name,'hist2',history_probe.measure,stage='middle')
        rows += replay(name,'pairs1',history_probe.measure,stage='pairs')
        records.extend(rows)
        high = min((r for r in rows if r['P']!=''),key=lambda r:r['P'])
        low = max((r for r in rows if r['N']!=''),key=lambda r:r['N'])
        p,n,t = high['P'],low['N'],high['theta']
        with Path('sensitivity.csv').open(encoding='utf-8-sig') as f:
            isolated, = [r for r in csv.DictReader(f,delimiter=';') if r['source']==name]
        all_p = min(p,float(isolated['P']))
        all_n = max(n,float(isolated['N']))
        summary.append(dict(source=name,P=p,N=n,p_case=high['case'],n_case=low['case'],
                        theta=t,margin_ppm=1e6*min(p-t,t-n)/t,combined_P=all_p,combined_N=all_n,
                        combined_best_ppm=1e6*(all_p-all_n)/(all_p+all_n),errors=' '.join(
                        r['case'] for r in rows if r['extra'] or r['missed'])))
    table(out/'history.csv',records)
    table(out/'history_bounds.csv',summary)
    if flows:
        for name in ('g7-D23T','g4-A23T','g4-A27T','g8-D27Trc'):
            streams.extend(replay(name,'flow1',stream_trial.measure,seconds=20,seed=22122026,
                                  modes=['clean','mixed','noise','pauses']))
            streams.extend(replay(name,'flow2',stream_trial.measure,seconds=20,seed=22122026,modes=['weak']))
        for name in ('g6-D23rc','g4-A23'):
            streams.extend(replay(name,'flow3',stream_trial.measure,seconds=20,seed=22122026,
                                  modes=['clean','mixed']))
        for i,j in [('g7-D23T','g4-A23T'),('g4-A27T','g8-D27Trc'),('g6-D23rc','g4-A23')]:
            require([r['design'] for r in streams if r['source']==i]==
                    [r['design'] for r in streams if r['source']==j],'different input files')
        # Report unmatched spikes after an ungraded completion separately,
        # without retrospectively assigning them to a required positive.
        for r in streams:
            prefix='flow3' if r['source'] in ('g6-D23rc','g4-A23') else (
                'flow2' if r['mode']=='weak' else 'flow1')
            file=Path(prefix+'-'+r['source'])/r['mode']/(r['policy']+'.json')
            d=json.loads(file.read_bytes())
            ungraded=[x['end'] for x in d['truth'] if x['label']=='ungraded']
            pending=sum(any(0<=spike-e<=500 for e in ungraded) for spike in d['actual']['extra'])
            r.update(extra_on_grey=pending,extra_outside_grey=r['extra']-pending)
        table(out/'streams.csv',streams)
    print('history',len(records),'streams',len(streams))


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('destination',type=Path)
    p.add_argument('--reference',type=Path)
    p.add_argument('--streams',action='store_true')
    a = p.parse_args()
    a.destination.mkdir()
    if a.reference:
        transfer(a.destination,a.reference.resolve())
    else:
        history(a.destination,a.streams)

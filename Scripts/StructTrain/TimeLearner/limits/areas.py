"""Audit one adaptive development cohort with no pooling of trials across targets."""
import csv
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require
from TimeLearner.packet_project_worker import sha, properties
from TimeLearner.limits.labelled_reader import verify
from TimeLearner.limits.omission import check as check_omission
from TimeLearner.limits.grid_probe import confirm
from TimeLearner.limits.stem_probe import read_signals, CASES
from TimeLearner.limits.plain_trial import check_graph
from TimeLearner.limits.fixed_grid import evaluate,encode

TASKS = {(60,100):'edge',(71,422):'C17R',(273,430):'C23',(272,478):'C27',
         (93,389):'C31',(249,293):'C32',(117,173):'C35'}


def read(path):
    return json.loads(path.read_bytes())


def radii(rows):
    # All legal pairs occur at their own distance, including ties and boundaries.
    require(rows[0][0]==0 and all(r[0]==i for i,r in enumerate(rows)),'hole in grid')
    bad = [d for d,n,_,hits,*_ in rows if hits!=n]
    firing = [d for d,n,_,hit,early,late,*_ in rows if hit+early+late]
    accept = min(bad)-1 if bad else rows[-1][0]
    reject = max(firing)+1 if firing else 0
    return (accept if accept>=0 else None,reject if reject<=rows[-1][0] else None)


def inspect_grid(folder,fit):
    grid = Path('grid')/folder.name
    test = grid.with_name('probe-'+folder.name)
    model = json.loads(properties(folder/'project')['PacketModel'])
    require(encode(fit,model)==(grid/'model.txt').read_text() and
            read(grid/'source.json')['data']==sha(grid/'peaks.gz'),'grid provenance')
    s,radial = evaluate(fit,grid/'peaks.gz')
    require(s==read(grid/'summary.json'),'changed summary')
    with (grid/'radial.csv').open() as f:
        require(list(csv.reader(f))[1:]==[list(map(str,r)) for r in radial],'radial trace')
    accept,reject = radii(radial)
    cases = {}
    diagnostics = []
    for path in sorted(test.glob('*/result.json')):
        r = read(path)
        case = path.parent
        name = case.name.split('_measure')[0]
        silent = name!=case.name
        row = s['chosen'][name]
        events,error = confirm(case,row,silent)
        graph = check_graph(case,dict(model,threshold=.99) if silent else model,fit['method'])
        require(r['input']==row and r['events']==events and r['graph']==graph and r['error']==error
                and r['binary']==fit['binary'] and r['model']==s['model'] and
                r['recording']==sha(case/'Signals/trace.csv'),'project verification')
        key = tuple(row['ticks']),silent
        require(key not in cases,'repeated input')
        cases[key]=r
        diagnostics.append(dict(source=folder.name,case=case.name,t2=row['ticks'][1],t3=row['ticks'][2],
                         distance=row['distance'],label=row['label'],predicted=row['first'],measurement=int(silent),
                         spikes=' '.join(map(str,events)),error=error))
    required = {(tuple(row['ticks']),False) for row in s['chosen'].values()}
    required.update((tuple(row['ticks']),True) for row in s['chosen'].values() if row['first']!='silent')
    require(set(cases)==required,'not all control inputs were run')
    c = s['counts']
    return dict(positive=s['positive'],hit=c.get('accept_hit',0),negative=s['negative'],false=s['false'],
                premature=c.get('reject_early',0),grey_hit=c.get('ungraded_hit',0),
                grey_silent=c.get('ungraded_silent',0),accept=accept,reject=reject,
                margin_ppm=s['fixed_margin']*1e6,max_error=s['max_error'],runs=len(cases)),diagnostics


def inspect_stem():
    rows = []
    for name in ('fixed','extended','gain','turn'):
        base = Path('probe2' if name in ('fixed','extended') else 'probe3')
        spec = read(base/(name+'.json'))
        for i,pair in enumerate(CASES):
            folder = base/(name+str(i))
            r = read(folder/'result.json')
            result,c,v = read_signals(folder,[20,*pair,520],spec)
            if not i:
                original,contacts,potential = result,c,v
            require(all(r[k]==value for k,value in result.items()) and r['equal_contacts']==(c==contacts)
                    and r['equal_stem']==(result['stem']==original['stem']) and r['equal_v']==(v==potential)
                    and sha(folder/'Signals/trace.csv')==r['recording'],'changed site signals')
            rows.append(dict(mode=name,t2=pair[0],t3=pair[1],gain=spec['gain'],turn_on=spec['turn_on'],
                             threshold=spec['threshold'],fronts=' '.join(str(x) for x,w in r['stem']),
                             widths=' '.join(str(w) for x,w in r['stem']),same_contacts=int(r['equal_contacts']),
                             same_potential=int(r['equal_v']),spikes=' '.join(str(x) for x,w in r['events'])))
    return rows


def translation(folder):
    """Compare the actual three-pulse waveforms and the prefix of a four-pulse foil."""
    def traces(name):
        with (folder/name/'Signals/trace.csv').open() as f:
            data = csv.reader(f)
            keys = next(data)
            return {k:x for k,x in zip(keys,zip(*[list(map(float,row)) for row in data])) if k!='model_time'}
    last,first,full = map(traces,['without_first','early_prefix','early'])
    require(len(first)==4 and first.keys()==last.keys()==full.keys(),'C23 channels')
    for k in first:
        require(last[k][253:]==first[k][:-253] and first[k][:520]==full[k][:520],'C23 translated triples')
    return dict(source=folder.name[5:],channels=len(first),lag=253,overlap=1347,before_fourth=520)


def table(path,rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,delimiter=';')
        w.writeheader()
        w.writerows(rows)


def main():
    out = Path(sys.argv[1])
    out.mkdir()
    fits,recordings = [],[]
    for job in sorted(Path('.').glob('*/job.json')):
        source=job.parent
        fit=verify(source)
        target=tuple(fit['target'][1:3])
        evidence=json.loads(properties(source/'project')['PacketEvidence'])
        spec=read(job)['calibration']
        row=dict(source=source.name,task=TASKS[target],t2=target[0],t3=target[1],method=fit['method'],
                 family=fit['family'],rule=fit['rule'],node=fit['node'],explicit=len(spec.get('training',[])),
                 override=int('stem' in spec),admitted=int(fit['success']),edits=evidence['edits'],
                 proposals=evidence['stability']['proposals'],wall_s=fit['wall'],windows=fit['windows'],
                 low=fit['measurement']['low'],high=fit['measurement']['high'],
                 limiter=' '.join(map(str,fit['limiter'][1:3])),weak=' '.join(map(str,fit['weak'][1:3])),
                 threshold=fit['threshold'],identity=fit['model'])
        if fit['success']:
            values,primary=inspect_grid(source,fit)
            row.update(values)
            recordings.extend(primary)
        else:
            require(not (source/'project/network').exists(),'failed model released')
        fits.append(row)
        print(source,row['admitted'],row.get('false'),row.get('accept'),row.get('reject'),flush=True)
    table(out/'models.csv',fits)
    table(out/'checked.csv',recordings)
    table(out/'stem.csv',inspect_stem())
    omissions,translations=[],[]
    for folder in sorted(Path('.').glob('omit-*')):
        if folder.is_dir():
            omissions.extend(check_omission(Path(folder.name[5:]),folder))
            if (folder/'early_prefix').is_dir() and '-D23' in folder.name:
                translations.append(translation(folder))
    if omissions:
        table(out/'omissions.csv',omissions)
    if translations:
        table(out/'translation.csv',translations)
    print('omissions including controls',len(omissions))
    print('attempts',len(fits),'admitted',sum(x['admitted'] for x in fits),'project runs',len(recordings),
          'max error',max(r['error'] or 0 for r in recordings))


if __name__=='__main__':
    main()

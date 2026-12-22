"""Paired open controls. A threshold-only fit uses one common, target-independent geometry."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require
from TimeLearner.packet_project_worker import sha,properties
from TimeLearner.limits.labelled_reader import verify,design
from TimeLearner.limits.areas import TASKS,read,inspect_grid,table
from TimeLearner.limits.fixed_grid import evaluate
from TimeLearner.limits.point_check import run as check_point

# Order per task: dendrite structural, dendrite electrical, axon structural, axon electrical.
# The additional-contact and custom stem experiments are not part of this comparison.
ASSIGNED = {
    'C17R':['exportT-D-tolerant','g4-D17Rrc','exportT-A-tolerant','g9c-AC17R-tolerant-2adapt'],
    'C23':['g3-D23','g3-D23rc','g4-A23','g9c-AC23-exact-2adapt'],
    'C27':['g4-D27T','g9c-DC27-tolerant-2adapt','g4-A27T','g9c-AC27-tolerant-2adapt'],
    'C35':['g9c-DC35-exact-1adapt','g3-D35rc','g3-A35','g9d-AC35-exact-2adapt']}


def geometry(method,r):
    if method=='A':
        return list(r['unit_links'])
    return [1,r['site'],r.get('middle_contacts',2),r['length'],r.get('tip',0)]


def main():
    out = Path(sys.argv[1])
    out.mkdir()
    results,controls = [],[]
    shared = {}
    groups,grids = {},{}
    for task,names in ASSIGNED.items():
        alternatives = []
        for i,name in enumerate(names):
            method = 'DA'[i//2]
            family = i%2+1
            base = Path(name)
            job = read(base/'job.json')
            require(TASKS[tuple(job['target'][1:3])]==task and job['method']==method
                    and job['baseline']==family,'incorrect comparator')
            fixed, = Path('.').glob('g9*-'+method+task+'-'+job['calibration']['rule']+'-'+str(family)+'fix')
            alternatives += [fixed,base]
        reference = None
        for source in alternatives:
            job = read(source/'job.json')
            name = source.name
            fit = verify(source)
            method = fit['method']
            family = fit['family']
            spec = job['calibration']
            frozen = spec.get('fixed_geometry',False)
            require(set(spec)-{'fixed_geometry'}=={'rule','version','rows'},'unpaired settings')
            panel = design(job)
            if reference is None:
                reference = panel
            require(panel==reference,'unpaired input panel')
            evidence = json.loads(properties(source/'project')['PacketEvidence'])
            r = evidence['request']
            structure = geometry(method,r)
            if frozen:
                require(shared.setdefault(method,structure)==structure,'geometry changed')
            if method=='A':
                require(r['gain']==2.1598832842500046 and r['turn_on']==.019279869369902336,'changed stem')
                electrical = r['synapse_ohms']
                nominal = [86e6]*4
            else:
                electrical = [r['resistance'],r.get('shared_resistance',86e6),r['middle_scale'],r['distal_scale']]
                nominal = [86e6,86e6,1,1]
            changed = sum(a!=b for a,b in zip(electrical,nominal))
            require(family==2 or not changed,'structural model adjusted electrical settings')
            comparable = (task,method,frozen)
            require(groups.setdefault(comparable,structure)==structure,'changed geometry between families')
            row=dict(source=name,task=task,method=method,rule=fit['rule'],family=family,frozen=int(frozen),
                     structure=' '.join(map(str,structure)),electrical=' '.join(map(str,electrical)),
                     changed=changed,admitted=int(fit['success']),proposals=evidence['stability']['proposals'],
                     edits=evidence['edits'],windows=fit['windows'],wall_s=fit['wall'],
                     calibration_gap=fit['measurement']['high']-fit['measurement']['low'],
                     threshold=fit['threshold'],graph_source='')
            if fit['success']:
                identity=tuple(sha(source/'project/network'/k) for k in
                               ['Model_00.xml','Parameters_00.xml','connections.json'])
                if identity not in grids:
                    values,primary=inspect_grid(source,fit)
                    grids[identity]=name,values
                    controls.extend(primary)
                other,values=grids[identity]
                row.update(values,graph_source=other)
                if name!=other:
                    s,_=evaluate(fit,Path('grid')/other/'peaks.gz')
                    require(s['false']==row['false'] and s['fixed_margin']*1e6==row['margin_ppm'],
                            'shared grid and calibration mismatch')
                    row.update(runs=0)
            results.append(row)
            print(task,name,fit['success'],row.get('false'),flush=True)
    require(len(results)==32,'missing control arm')
    table(out/'controls.csv',results)
    table(out/'control_signals.csv',controls)
    points=[]
    for task,job in [('C17R','g9-DC17R-tolerant-1fix'),('C23','g9-AC23-exact-2fix'),
                     ('C27','g9b-DC27-tolerant-2fix'),('C35','g9-AC35-exact-1fix')]:
        root=Path('point')/('check-'+task)
        values=check_point(argparse.Namespace(job=Path(job)/'job.json',grid=Path('point'),
                                             output=root,loader=None,exe=None))
        require(all(v['task']==task for v in values),'wrong direct test')
        points.extend(values)
    table(out/'point.csv',points)
    print('direct controls',len(list(Path('point').glob('check-*/*/result.json'))))
    print('attempts',len(results),'admitted',sum(x['admitted'] for x in results),'graphs',len(grids),
          'windows checked',len(controls))


if __name__=='__main__':
    main()

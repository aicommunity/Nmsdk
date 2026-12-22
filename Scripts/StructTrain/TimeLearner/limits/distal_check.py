"""Verify the additional first contact and controls with and without mined foils."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_comparison import require
from TimeLearner.packet_project_worker import properties, sha
from TimeLearner.limits.labelled_reader import verify
from TimeLearner.limits.areas import TASKS,read,inspect_grid,table,translation,check_omission
from TimeLearner.limits.fixed_grid import evaluate


def main():
    out = Path(sys.argv[1])
    out.mkdir()
    checks,controls,omissions,shifted = [],[],[],[]
    models = {}
    for job in sorted(Path('.').glob('g[78]-*/job.json')):
        source=job.parent
        name=source.name
        fit=verify(source)
        target=tuple(fit['target'][1:3])
        evidence=json.loads(properties(source/'project')['PacketEvidence'])
        spec=read(job)['calibration']
        request=evidence['request']
        require(spec['first_contact'] and fit['method']=='D','attempt identity')
        row=dict(source=name,task=TASKS[target],family=fit['family'],rule=fit['rule'],node=fit['node'],
                 examples=len(spec.get('training',[])),admitted=int(fit['success']),edits=evidence['edits'],
                 proposals=evidence['stability']['proposals'],wall_s=fit['wall'],windows=fit['windows'],
                 low=fit['measurement']['low'],high=fit['measurement']['high'],
                 site=request['site'],length=request['length'],tip=request['tip'],
                 contacts=3+request.get('middle_contacts',2),threshold=fit['threshold'],graph_source='')
        models[name]=fit
        if not fit['success']:
            require(not (source/'project/network').exists(),'failed model released')
        else:
            reference=name
            if name in ('g7-D23Trep','g8-D23T','g8-D27ctrl'):
                sibling='g7-D27T' if target==(272,478) else 'g7-D23T'
                if name.endswith('rep'):
                    require(fit['signal']==models[sibling]['signal'] and fit['model']==models[sibling]['model']
                            and fit['node']!=models[sibling]['node'],'different replica')
                a=source/'project/network'
                b=Path(sibling)/'project/network'
                same=all(sha(a/f)==sha(b/f) for f in ('connections.json','Model_00.xml','Parameters_00.xml'))
                if same:
                    reference=sibling
                require(not name.endswith('rep') or same,'replica graph changed')
            if reference==name:
                values,primary=inspect_grid(source,fit)
                controls.extend(primary)
            else:
                summary,_=evaluate(fit,Path('grid')/reference/'peaks.gz')
                values=next(dict(x) for x in checks if x['source']==reference)
                require(values['false']==summary['false'] and values['threshold']==summary['threshold']
                        and values['margin_ppm']==summary['fixed_margin']*1e6,'reused classifier mismatch')
                values={k:values[k] for k in ('positive','hit','negative','false','premature','accept','reject','margin_ppm')}
                values.update(runs=0,max_error=summary['max_error'])
            row.update(**values,graph_source=reference)
        folder=Path('omit-'+name)
        if folder.is_dir():
            omissions.extend(check_omission(source,folder))
            if (folder/'early_prefix').is_dir():
                shifted.append(translation(folder))
        checks.append(row)
        print(name,row['admitted'],row['graph_source'],row.get('false'),row.get('accept'),row.get('reject'),flush=True)
    table(out/'distal.csv',checks)
    table(out/'distal_checked.csv',controls)
    table(out/'distal_omissions.csv',omissions)
    table(out/'distal_translation.csv',shifted)
    print('attempts',len(checks),'controls',len(controls),'omissions',len(omissions),
          'max error',max(r['error'] or 0 for r in controls))


if __name__=='__main__':
    main()

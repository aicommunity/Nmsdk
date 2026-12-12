"""Audit existing finite queue receipts. Never create a lock, start a job or open Test samples."""
import argparse
import hashlib
import json
from pathlib import Path

from search_evidence import require, TOLERANCES

QUEUE = 'short20k-evaluation-queue-20261212-a2'
WORK = '/media/user/Data/Nmsdk-DendrTimeLearner-2-Work'
PRIMARY = '/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data'
CHANNELS = ('classic','branch')


def job(phase, top, variant):
    return f'short20k-{phase}-{top}-{variant.lower()}-20261212-a1'


def decide(results):
    choices, admissions = [], []
    for top in CHANNELS:
        passed = [v for v in ('F1','F5') if results[top,v]['Cal_passed']]
        selected = passed[0] if passed else None
        choices.append(dict(topology=top, variant=selected))
        if selected is None:
            continue
        for variant in [selected]+(['F'] if results[top,'F']['Cal_passed'] else []):
            value = results[top,variant]
            require(value['threshold'] is not None and value['threshold_status']=='confirmed', 'threshold')
            admissions.append(dict(job=job('test',top,variant), source_Cal_job=job('cal',top,variant),
                source_model_path=value['selected_model_path'], model_sha256=value['selected_model_sha256'],
                model_revision=value['selected_model_revision'], threshold=value['threshold']))
    return choices, admissions


def audit(base, primary, replica, docs, *, partial=False):
    sources = {}
    def read(path):
        require(0 < path.stat().st_size <= 2*1024**2, 'oversize '+str(path))
        data = path.read_bytes()
        sources[str(path)] = hashlib.sha256(data).hexdigest()
        return json.loads(data)

    queue = base/'readbacks'/QUEUE
    q = read(base/'controls'/QUEUE/'request.json')
    pairs = [[job('search',top,v),job('cal',top,v)] for top in CHANNELS for v in TOLERANCES]
    tests = [cal.replace('-cal-', '-test-') for _,cal in pairs]
    require(q['Cal_pairs']==pairs and q['possible_Test_jobs']==tests, 'queue enumeration')
    results, rows, witnesses, closed = {}, [], [], []
    latest = 0
    for top in CHANNELS:
        for v in TOLERANCES:
            train, cal = job('search',top,v), job('cal',top,v)
            stem = 'Short'+top.title()+v
            cal_doc = docs/(stem+'Cal-20261212-a1.json')
            if partial and not cal_doc.exists():
                continue
            td, cd = read(docs/(stem+'-20261212-a1.json')), read(cal_doc)
            require(td['job']==train and td['archive_verified'] and td['status']=='closed'
                    and cd['job']==cal and td['final_revision']==cd['source_revision'], cal)
            for name, bridge, receipt in ((train,'search',td), (cal,'evaluation',cd)):
                proof = primary/'runs'/q[bridge+'_archive_bridge']/(name+'.json')
                witness = read(proof)
                require(witness['request_id']==name and witness['replica_verified']
                        and witness['resource_closure_verified'] and witness['archive_within_original_case_budget']
                        and sources[str(proof)]==receipt['sources'][str(proof)], 'archive '+name)
                witnesses.append(dict(path=PRIMARY+'/'+proof.relative_to(primary).as_posix(),sha256=sources[str(proof)]))
                closure = base/'readbacks'/('short20k-'+bridge+'-queue-20261212-a2')/'closures'/(name+'.json')
                seal = read(closure)
                require(seal['request_id']==name and seal['all_controllers_and_Native_closed']
                        and sources[str(closure)]==receipt['sources'][str(closure)], 'closure '+name)
                latest = max(latest, seal['recorded_unix'])
                folder = base/'readbacks'/name
                require(not (folder/'failure.json').exists(), 'technical case requires separate audit')
                metadata = []
                for leaf in ('result.json','terminal.json'):
                    path = folder/leaf
                    value = read(path)
                    require(receipt['sources'][str(path)]==sources[str(path)], 'receipt '+leaf)
                    metadata.append(dict(path=WORK+'/'+path.relative_to(base).as_posix(),sha256=sources[str(path)]))
                    if leaf=='result.json' and name==cal:
                        results[top,v] = value
                closed.append(dict(job=name, metadata_files=metadata))
            r = results[top,v]
            require(r['source_Train_job']==train and r['condition_id']==td['condition'] and r['variant']==v
                    and r['Cal_passed'] is cd['Cal_passed'] and r['threshold']==cd['confirmed']
                    and r['source_model_revision']==td['final_revision'] and not r['Test_used']
                    and not r['Test_launched'] and not r['automatic_retry'], 'Cal source '+cal)
            rows.append(dict(job=cal,source_Train_job=train,status='closed_valid',Cal_passed=r['Cal_passed'],
                             variant=v,condition_id=td['condition']))
    if partial:
        return dict(scope='closed inputs only', validated=[r['job'] for r in rows],sources=sources)
    choices, admissions = decide(results)
    lock_path = queue/'preTest-lock.json'
    lock = read(lock_path)
    digest = sources[str(lock_path)]
    for root in (primary, replica):
        path = root/'runs/short20k-study-control-20261212-a1/preTest-lock.json'
        require(read(path)==lock and sources[str(path)]==digest, 'lock copies')
    require(lock['all_Train_and_Cal_closed'] and lock['Test_calls_before_lock']==0
            and lock['selection_rule']=='F1_else_F5_else_none' and not lock['automatic_retry']
            and latest<=lock['recorded_unix'] and lock['Cal_rows']==rows and lock['closed_sources']==closed
            and lock['closed_source_witnesses']==witnesses and lock['choices']==choices
            and lock['Test_admissions']==admissions, 'preTest lock mismatch')
    terminal = read(queue/'terminal.json')
    require(terminal['execution']=='completed' and terminal['validity']=='valid' and terminal['Cal']==rows
            and terminal['choices']==choices and terminal['Test_admissions']==admissions, 'terminal mismatch')
    admitted = {a['job'] for a in admissions}
    skipped = []
    for name in tests:
        c = read(queue/'closures'/(name+'.json'))
        proof = read(primary/'runs'/q['evaluation_archive_bridge']/(name+'.json'))
        require(c['request_id']==proof['request_id']==name and c['recorded_unix']>=lock['recorded_unix'], name)
        launch = queue/(name+'-launch.json')
        control, folder = base/'controls'/name, base/'readbacks'/name
        if name not in admitted:
            require(c['skipped'] and proof['skipped'] and c['reason']==proof['reason']=='not_selected_before_Test'
                    and c['Native_calls']==proof['Native_calls']==0 and not launch.exists()
                    and not control.exists() and not folder.exists(), 'unverified skip '+name)
            skipped.append(name)
        else:
            local = control/'preTest-lock.json'
            require(read(local)==lock and sources[str(local)]==digest and read(launch)['job']==name
                    and read(folder/'case-start.json')['started_unix']==c['case_started_unix']>=lock['recorded_unix']
                    and c['all_controllers_and_Native_closed'] and proof['replica_verified']
                    and proof['resource_closure_verified'], 'Test launch '+name)
    return dict(scope='queue admission and exclusions only',lock_sha256=digest,lock_unix=lock['recorded_unix'],
                latest_source_M40_closure_unix=latest, choices=choices, admissions=admissions,
                skipped=skipped, sources=sources)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    for arg in ('base','primary','replica','docs','output'):
        parser.add_argument(arg, type=Path)
    parser.add_argument('--partial', action='store_true')
    args = vars(parser.parse_args())
    output = args.pop('output')
    result = audit(**args)
    with output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
    print({k:v for k,v in result.items() if k!='sources'})

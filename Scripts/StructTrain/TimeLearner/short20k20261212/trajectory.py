"""Read the closed Train record on Elder. No controller replay or model calls."""
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
import time

if not __debug__:
    raise RuntimeError('checks required')
job, attempt = sys.argv[1:]
assert re.fullmatch('short20k-search-(classic|branch)-f[15]?-20261212-a1', job)
assert re.fullmatch('a[1-9][0-9]*', attempt)
base = Path('/home/user/dendr-timelearner2')
sdk = Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Work/sdk/short20k-sdk-20261212-a1')
root = base/'archive-restores/short20k-search-archive-bridge-20261212-a3'/job/job
proof = Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data/runs/short20k-search-archive-bridge-20261212-a2')/(job+'.json')
out = base/'readbacks'/(job.replace('search-', 'trajectory-')[:-2]+attempt)
sys.path.insert(0, str(sdk))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.artifact_context import artifact_scope
from Scripts.StructTrain.TimeLearner.native_evidence import load, parse_json_bytes
from Scripts.StructTrain.TimeLearner.terminal_package_evidence import _summary
from Scripts.StructTrain.TimeLearner.composite_certificate_evidence import accepted_measurement_records
from Scripts.StructTrain.TimeLearner.composite_summary_evidence import _measurement

def extract():
    witness = load(proof)
    assert all(witness[k] is True for k in ('replica_verified','archive_within_original_case_budget','resource_closure_verified'))
    result = load(root/'result.json')
    audit = load(root/'case/independent-training.json')['training_audit']['source_audit']['summary']
    native = root/'case/train-native'
    with artifact_scope(native) as scope:
        execution = load(native/'execution.json')
        package = load(native/execution['package_path'])
        assert package['sha256'] == result['source_state_sha256']
        assert package['model_revision'] == result['actual_model_revision']
        item, = [a for a in execution['artifacts'] if a['path'] in ('train_stopped_summary.json','train_learned_summary.json')]
        path = native/item['path']
        assert 0 < item['bytes'] <= 256*1024**2
        raw = path.read_bytes() if path.is_file() else scope.resolver.read_bytes(scope.reference(path),maximum_bytes=item['bytes'])
        assert len(raw) == item['bytes'] and hashlib.sha256(raw).hexdigest() == item['sha256']
        terminal = parse_json_bytes(raw)
        summary = _summary(terminal,package)
    history = package['historical_state']
    archive = history['measurement_archive']
    records = {r['group_id']:r for r in archive['records']}
    references, _ = accepted_measurement_records(archive)
    targets = {r['logical_request']['input_id']:r['measurement']['raw_potential'] for r in references}
    tol = summary['tolerances']
    rows = []
    for c in summary['candidates']:
        measured = _measurement(records,c['measurement_group_id'],c['semantic_proof_id'])
        anchor = _measurement(records,c['anchor_group_id'],c['anchor_semantic_proof_id'])
        for rec, prefix in ((measured,''),(anchor,'anchor_')):
            q = rec['logical_request']
            assert rec['purpose']=='search' and q['trial_id']==c[prefix+'trial_id']
            assert q['base_model_revision']==c['model_revision'] and q['model_epoch']==c['model_epoch']
        q = measured['logical_request']
        assert q['input_index']==c['input_index']
        x,y = measured['measurement'],anchor['measurement']
        target = targets[q['input_id']]
        low, high = x['arrival']-y['plateau_end'],x['plateau_end']-y['arrival']
        amp = x['raw_potential']-target
        assert (low,high,amp)==(c['timing_low'],c['timing_high'],c['amplitude_residual'])
        assert c['within_amplitude']==(abs(amp)<=tol['amplitude_absolute']+tol['amplitude_relative']*abs(target))
        assert c['within_timing']==(max(abs(low),abs(high))<=tol['sync'])
        def peak_record(record):
            m = record['measurement']
            peak = m['actual_peak']
            origin = m['actual_origin_time']
            assert peak['time']-origin == m['arrival']
            assert peak['plateau_end']-origin == m['plateau_end']
            assert peak == record['selection']['geometry']['measured_maximum']
            return dict(peak=peak, origin=origin, arrival=m['arrival'], end=m['plateau_end'],
                        stimuli=record['raw_trials'][0]['actual_stimuli'])
        rows.append(dict(c,reference_raw=target,amplitude_percent=100*amp/target,
                         current_peak=peak_record(measured),anchor_peak=peak_record(anchor)))
    assert audit['summary_consistent'] and audit['candidates_recomputed']==len(rows)
    event = terminal['terminal_event'] or {}
    assert history['trained_inputs']==summary['actual_parameters']
    assert history['model_revision']==summary['actual_model_revision']
    assert history['model_epoch']==summary['model_epoch']
    if event:
        assert history['trained_inputs']==event['search_terminal_parameters']
        assert history['model_revision']==event['search_terminal_revision']
    at_stop = []
    for record in archive['records']:
        logical = record['logical_request']
        if record['purpose']!='search' or logical['model_epoch']!=history['model_epoch']:
            continue
        assert logical['base_model_revision']==history['model_revision']
        at_stop.append(dict(trial_id=logical['trial_id'],input_index=logical['input_index'],
                            group=record['group_id'],consumed=record['consumed'],
                            measured=record['measurement'] is not None, windows=len(record['raw_trials'])))

    def scalars(obj):
        return {k:v for k,v in obj.items() if isinstance(v,(str,float,int,bool))}
    return dict(job=job,root=str(root),source=item,package_sha256=package['sha256'],tolerances=tol,
                initial_revision=result['initial_model_revision'],actual_revision=package['model_revision'],
                transcript_revision=history['model_revision'],terminal=scalars(event),selected=scalars(event.get('selected') or {}),
                search_stop_parameters=history['trained_inputs'],search_stop_groups=at_stop,
                accepted=summary['accepted_parameters'],actual=terminal['parameters'],candidates=rows,
                rejections=summary['rejections'],controller_replayed=False,new_model_windows=0)

main = Reservations.open_existing(Path('/home/user/timelearner-refactor/resource-reservations.sqlite3'))
out.mkdir()
lease = main.reserve('dtl2-'+out.name,[dict(path=str(p),access='write' if p==out else 'read')
                    for p in (sdk,root,proof.parent,out)],ttl_seconds=900,
                    demands=dict(memory_bytes=4*1024**3,disk_bytes=64*1024**2,slots=1))
try:
    payload = json.dumps(extract(),indent=2,allow_nan=False)
    assert len(payload)<1024**2
    (out/'terminal.json').write_text(payload+'\n')
finally:
    for retry in range(60):
        try:
            main.release(lease['token'],note='Closed trajectory readback only')
            break
        except sqlite3.OperationalError as e:
            if 'locked' not in str(e) or retry==59:
                raise
            time.sleep(2)
print(payload)

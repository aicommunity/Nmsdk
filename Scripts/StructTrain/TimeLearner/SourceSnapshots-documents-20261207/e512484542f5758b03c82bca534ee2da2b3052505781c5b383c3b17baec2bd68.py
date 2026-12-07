"""Restore actual legacy-routing primary, then audit graphs, JUnit and traces.

No native process is launched. The original fixture failure, reproduced defect,
boundary-only correction and full following-burst acceptance remain distinct.
Archived runtime bytes are checked without admitting relocated executables.
"""
from pathlib import Path
import csv
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback


def audit_frozen_inhibitory_probe(primary, result, graphs, rows):
    """Bind every final inhibitory bank to actual input/output samples."""
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    revisions=[]
    for name in ('frozen-graph.json','final-graph.json'):
        value=load(primary/name);identity=value['identity']
        require(identity['valid'] and canonical_model_sha256(identity['model'])==identity['sha256'],
                'inhibition_reader_frozen_identity')
        revisions.append(identity['sha256'])
        require(abs(value['model_time']-result['second_tip_move_model_time' if name.startswith('frozen') else 'final_model_time'])<=1e-10,
                'inhibition_reader_frozen_graph_time')
    targets=sorted(graphs[-1]['inh_targets'])
    require(result['frozen_following_probe'] is True and
            result['control_stop_kind']=='external_stop_after_second_tip_move' and
            result['training_convergence_certified'] is False and
            len(set([*revisions,result['frozen_model_revision'],result['final_model_revision'],
                     graphs[-1]['model_revision']]))==1 and
            targets==result['frozen_inhibitory_targets'], 'inhibition_reader_frozen_scope_or_final_graph')
    path=primary/'inhibitory-probe.csv'
    with path.open(newline='',encoding='utf8') as stream:
        reader=csv.reader(stream)
        require(next(reader)==['model_time','source_output',
                *[p+suffix for p in targets for suffix in (':input',':output')]],
                'inhibition_reader_frozen_CSV_columns')
        probe=[list(map(float,row))for row in reader]
    source=[row for row in rows if row[0]>=result['second_tip_move_model_time']]
    require(len(probe)==len(source)>1 and
            all(len(row)==2+2*len(targets) and all(math.isfinite(v)for v in row) and
                row[:2]==original[:2] and all(row[2+2*i]==row[1] for i in range(len(targets)))
                for row,original in zip(probe,source)), 'inhibition_reader_frozen_trace_clock_or_inputs')
    first=next((i for i,row in enumerate(probe)if row[1]>0),None)
    require(first is not None and first>0,'inhibition_reader_frozen_pre_stimulus_baseline_missing')
    baseline={p:probe[first-1][3+2*i]for i,p in enumerate(targets)}
    excursions={p:max(abs(row[3+2*i]-baseline[p])for row in probe[first:])for i,p in enumerate(targets)}
    declared=result['frozen_inhibitory_output_excursions']
    require(set(declared)==set(excursions) and all(v>1e-12 and
            type(declared[p])in(int,float) and math.isfinite(declared[p]) and
            math.isclose(v,declared[p],rel_tol=1e-12,abs_tol=0.)for p,v in excursions.items()),
            'inhibition_reader_frozen_outputs_not_measured_or_mismatched')
    return dict(model_revision=revisions[0],targets=targets,rows=len(probe),baseline=baseline,
                output_excursions=excursions,source=file_record(path),
                independent_inhibitory_waveform_recording=True,training_convergence_certified=False)


def audit_inhibition_groups(restored, guard, *, frozen=False):
    """Independent physical-node/port and CSV review of the declared eight cases."""
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
    groups = {'NextSeg':(True,False,1), 'SegEI':(False,True,2),
              'BothDistinct':(True,True,2), 'BothCoincident':(True,True,1)}
    reviewed = []
    for label,(next_segment,segment_ei,delta) in groups.items():
        output = restored/(label+'-output')/'regression'
        ids = ['TimeLearnerLegacyGrowthRouting.Classic'+norm+label for norm in ('Ns','Rs')]
        junit = audit_junit(output/'native.xml', ids, full_names=True)
        require(junit['assertion_status']=='passed' and junit['expected']==junit['observed']==2,
                'inhibition_reader_JUnit_inventory_or_outcome')
        offsets = ({1} if next_segment else set()) | ({delta} if segment_ei else set())
        headroom = max(offsets)
        for norm in ('Ns','Rs'):
            primary = output/'native/legacy-growth-routing'/(norm+'-'+label)
            result = load(primary/'result.json'); graphs = []
            require(result['schema_version']==(4 if frozen else 3) and result['normalization']==norm and
                    result['inhibition_case']==label and result['next_segment_inhibition'] is next_segment and
                    result['segment_ei'] is segment_ei and result['segment_ei_delta']==delta and
                    all(result[k] is True for k in ('ordinary_scheduler','two_tip_moves_observed',
                        'external_listener_preserved','foreign_input_preserved','following_burst_observed')) and
                    result['new_scientific_Train_credit'] is False and result['scientific_verdict'] is None,
                    'inhibition_reader_result_scope')
            for path in sorted(primary.glob('routing-*.json'),key=lambda p:int(p.stem.split('-')[-1])):
                record = load(path); identity = record['identity']; model = identity['model']
                require(identity['valid'] and canonical_model_sha256(model)==identity['sha256'],
                        'inhibition_reader_model_identity')
                ends = {}
                for node in model['nodes']:
                    match = re.fullmatch(r'\$\.Dendrite([1-4])_([1-9][0-9]*)',node['path'])
                    if match:
                        branch,segment=map(int,match.groups());ends[branch]=max(ends.get(branch,0),segment)
                require(set(ends)=={1,2,3,4} and all(end>headroom for end in ends.values()),
                        'inhibition_reader_physical_dendrites_or_headroom')
                tips = {branch:end-headroom for branch,end in ends.items()}
                expected_exc=set()
                for node in model['nodes']:
                    match=re.fullmatch(r'\$\.Dendrite([1-4])_([1-9][0-9]*)\.ExcSynapse([1-9][0-9]*)',node['path'])
                    if match and tips[int(match[1])]==int(match[2]) and (norm=='Ns' or int(match[3])==1):
                        expected_exc.add(node['path'][2:])
                expected_inh={'Dendrite'+str(branch)+'_'+str(tip+offset)+'.InhSynapse1'
                              for branch,tip in tips.items() for offset in offsets}
                ports=[b for b in model['bindings'] if b.get('kind')=='stimulus_port' and b.get('source')=='burst']
                actual_exc={b['target'][2:-6]for b in ports if '.ExcSynapse'in b['target'] and b['target'].endswith(':Input')}
                actual_inh={b['target'][2:-6]for b in ports if '.InhSynapse'in b['target'] and b['target'].endswith(':Input')}
                require(expected_exc==actual_exc==set(record['expected'])==set(record['actual']) and
                        expected_inh==actual_inh==set(record['inhibitory_expected'])==set(record['inhibitory_actual']) and
                        not record['extra'] and not record['missing'], 'inhibition_reader_actual_port_inventory')
                foreign=[b for b in model['bindings']if b.get('kind')=='stimulus_port' and b.get('source')=='foreign']
                require((record['foreign_control_attached'] and len(foreign)==1 and
                         foreign[0]['target']=='$.Dendrite1_2.ExcSynapse1:Input') or
                        (not record['foreign_control_attached'] and not foreign), 'inhibition_reader_foreign_port')
                graphs.append(dict(model_revision=identity['sha256'],model_time=record['model_time'],
                    physical_ends={str(k):v for k,v in ends.items()},tips={str(k):v for k,v in tips.items()},
                    exc_targets=sorted(actual_exc),inh_targets=sorted(actual_inh)))
            require(len(graphs)==result['checkpoints'] and len(graphs)>=3,'inhibition_reader_graph_count')
            with (primary/'trace.csv').open(newline='',encoding='utf8') as stream:
                reader=csv.reader(stream)
                require(next(reader)==['model_time','source_output','listener_input','foreign_output',
                                      'soma1','soma2','soma3','soma4'],'inhibition_reader_CSV_schema')
                rows=[list(map(float,row))for row in reader]
            require(rows and all(len(row)==8 and all(math.isfinite(v)for v in row) and
                    row[1]==row[2] and row[3]==0 for row in rows) and
                    all(abs(row[0]-(i+1)/2000.)<=1e-10 for i,row in enumerate(rows)),
                    'inhibition_reader_CSV_clock_or_controls')
            previous=0.;edges=[]
            for row in rows:
                if row[1]>0 and previous<=0:edges.append(row[0])
                previous=row[1]
            following=[t for t in edges if t>result['second_tip_move_model_time']]
            excursions=result['inhibitory_output_excursions']
            require(len(following)==len(result['following_burst_onsets'])==4 and
                    all(abs(a-b)<=1e-10 for a,b in zip(following,result['following_burst_onsets'])) and
                    all(abs(following[i+1]-following[i]-dt)<=1/2000.+1e-12 for i,dt in enumerate((.08,.16,.24))) and
                    rows[-1][0]>=following[-1]+.5-1e-10 and
                    abs(rows[-1][0]-result['final_model_time'])<=1e-10 and
                    sum(row[1]>0 for row in rows)==result['source_positive_samples'] and
                    type(excursions)is dict and set(graphs[-1]['inh_targets'])<=set(excursions) and
                    all(type(v)in(int,float)and math.isfinite(v)and v>1e-12 for v in excursions.values()),
                    'inhibition_reader_following_burst_window_or_response')
            observed=dict(case=label,normalization=norm,graphs=graphs,rows=len(rows),
                following_burst_onsets=following,final_model_time=rows[-1][0],inhibitory_output_excursions=excursions,
                independent_inhibitory_waveform_recording=False,scientific_Train_credit=False)
            if frozen:
                observed['frozen_probe']=audit_frozen_inhibitory_probe(primary,result,graphs,rows)
                observed['independent_inhibitory_waveform_recording']=True
            reviewed.append(observed)
            guard()
    return reviewed


def audit_runtime_bytes(restored, expected_count, expected_labels=None):
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    runtimes=[]
    for path in sorted((restored/'runtimes').glob('*/manifest.json')):
        manifest=load(path);records=[manifest['executable'],manifest['app_ini'],manifest['compiler'],*manifest['resolved_libraries']]
        for record in records:
            actual=file_record(path.parent/'sha256'/record['sha256'])
            require((actual['size'],actual['sha256'])==(record['size'],record['sha256']),'growth_reader_runtime_bytes_mismatch')
        runtimes.append(dict(label=path.parent.name,declared_files=len(records),relocated_runtime_admitted=False))
    require(len(runtimes)==expected_count and (expected_labels is None or
            {r['label']for r in runtimes}==set(expected_labels)),'growth_reader_runtime_inventory')
    return runtimes


def run(request):
    C = Path(request).resolve(strict=True).parent
    q = json.loads((C/'request.json').read_bytes())
    B, A, D, AR = map(Path, (q[k] for k in ('base', 'actor', 'data', 'archive')))
    O = B/'readbacks'/q['job_id']
    W = D/'workspaces/growth-routing-reader'/q['job_id']
    if O.exists() or W.exists():
        raise ValueError('growth_reader_output_exists')
    O.mkdir(); W.mkdir(parents=True)
    log = (O/'worker.log').open('x', encoding='utf8', buffering=1)
    sys.stdout = sys.stderr = log
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(A))
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations, coalesce_resource_requests
    from Scripts.StructTrain.TimeLearner.external_archive import resolve, materialize, store_data2, _data_root
    from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle, RETAIN_ALIASES
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
    from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
    from Scripts.StructTrain.TimeLearner.closed_native_collection import verify_closed_namespace
    stop = threading.Event(); errors = []; begun = time.monotonic()
    pool = disk = lease = dl = thread = None

    def write(name, value):
        return write_json_record(O/name, value, output_root=O)

    def guard():
        require(not errors and time.monotonic()-begun < 3600 and not (C/'cancel.request').exists(),
                'growth_reader_cancel_wall_or_monitor')
        require(shutil.disk_usage(B).free >= int(1.5*1024**3) and
                _allocated_output_bytes(O) <= 32*1024**2, 'growth_reader_local_bound')
        require(shutil.disk_usage(D).free >= 32*1024**3 and
                _allocated_output_bytes(W) <= 2*1024**3, 'growth_reader_data_bound')
        if lease: pool.heartbeat(lease['token'], ttl_seconds=1200)
        if dl: disk.heartbeat(dl['token'], ttl_seconds=1200)

    try:
        require(file_record(C/'worker.py')['sha256'] == q['worker_sha256'], 'growth_reader_worker_changed')
        require(shutil.disk_usage(B).free >= int(1.5*1024**3)+32*1024**2, 'growth_reader_local_admission')
        _data_root(D); before = _source_snapshot(A, q['actor_commit'])
        pool = Reservations.open_existing(B/'resource-reservations.sqlite3')
        disk = Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3')
        lease = pool.reserve(q['job_id'], coalesce_resource_requests([
            dict(path=str(p), access=a) for p, a in
            [(A, 'read'), (C, 'read'), (AR, 'read'), (D/'archive', 'read'), (O, 'write')]]),
            ttl_seconds=1200, demands=dict(slots=1, memory_bytes=1024**3, disk_bytes=32*1024**2))
        reuse = q.get('reuse_restored_primary')
        reused = None
        data_resources = [dict(path=str(W), access='write')]
        if reuse:
            reused = Path(reuse['directory'])
            require(reused.resolve(strict=True) == reused and reused.name == 'restored' and
                    reused.is_relative_to(D/'workspaces/growth-routing-reader'), 'growth_reader_reuse_path')
            require(subprocess.check_output(['systemctl','--user','show','tl-'+reuse['job_id']+'.service',
                    '-p','MainPID'], text=True).strip() == 'MainPID=0', 'growth_reader_reuse_owner_live')
            data_resources.append(dict(path=str(reused), access='read'))
        dl = disk.reserve(q['job_id'], data_resources, ttl_seconds=1200,
                          demands=dict(disk_bytes=2*1024**3))
        write('reservations.json', dict(main=lease, shared=dl))
        write('owner.json', dict(pid=os.getpid(), unit=q['unit'],
            start_ticks=Path('/proc/self/stat').read_text().rsplit(') ', 1)[1].split()[19],
            boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))

        def watch():
            while not stop.wait(10):
                try: guard()
                except BaseException as error:
                    errors.append(repr(error)); import _thread; _thread.interrupt_main(); return
        thread = threading.Thread(target=watch, daemon=True); thread.start(); guard()
        catalogue = load(resolve(q['catalogue'], AR, data_root=D))
        require(catalogue['kind'] == 'timelearner_closed_native_regression_primary', 'growth_reader_catalogue_kind')
        source = W/'source'; source.mkdir()
        for name in ('bundle.json', 'primary.tar.xz'):
            materialize(catalogue['objects'][name], source/name, AR, data_root=D)
        bundle = load(source/'bundle.json'); restored = reused or W/'restored'
        if reused:
            verify_closed_namespace(restored, [dict(root=str(restored), relative_path=name,
                expected_bytes=record['bytes'], expected_sha256=record['sha256'])
                for name,record in bundle['members'].items()], {})
        else:
            restore_native_bundle(source/'bundle.json', restored, compatibility=RETAIN_ALIASES)
        require(len(bundle['members']) == catalogue['members'] and
                bundle['expanded_bytes'] == catalogue['expanded_bytes'], 'growth_reader_inventory_mismatch')
        review_kind=q.get('review_kind')
        require(review_kind in (None,'growth_inhibition_v1','growth_inhibition_v2'),'growth_reader_unknown_review_kind')
        if review_kind in ('growth_inhibition_v1','growth_inhibition_v2'):
            cases=audit_inhibition_groups(restored,guard,frozen=review_kind=='growth_inhibition_v2')
            runtimes=audit_runtime_bytes(restored,1,['inhibition'])
            require(_source_snapshot(A,q['actor_commit'])==before,'growth_reader_actor_changed');guard()
            receipt=dict(kind='timelearner_growth_inhibition_primary_independent_reader',schema_version=1,
                review_kind=review_kind,
                catalogue=q['catalogue'],members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],
                all_primary_bytes_restored=True,cases=cases,declared_runtime_bytes_checked=runtimes,
                independent_scientific_Train=False,new_Native_calls=0,scientific_verdict=None)
            write('receipt.json',receipt);ref=store_data2(O/'receipt.json',D)
            write('terminal.json',dict(execution='completed',validity='valid_independent_growth_inhibition_primary',
                receipt=ref,members=receipt['members'],cases=len(cases),source_files_unchanged=True,
                new_Native_calls=0,scientific_verdict=None))
            return
        expected_ids = ['TimeLearnerLegacyGrowthRouting.ClassicNs', 'TimeLearnerLegacyGrowthRouting.ClassicRs']
        stages = []; traces = {}
        labels = {2:'original_fixture_failure', 3:'original_source_defect',
                  4:'corrected_boundary_only', 5:'corrected_following_burst'}
        for index, label in labels.items():
            primary = restored/('source'+str(index)+'-output')/'regression'
            junit = audit_junit(primary/'native.xml', expected_ids, full_names=True)
            expected_status = 'failed' if index in (2, 3) else 'passed'
            require(junit['assertion_status'] == expected_status and junit['observed'] == 2,
                    'growth_reader_JUnit_outcome_changed')
            stage = dict(label=label, assertion_status=expected_status, normalizations=[])
            for norm in ('Ns', 'Rs'):
                directory = primary/'native/legacy-growth-routing'/norm
                graphs = []
                for path in sorted(directory.glob('routing-*.json'), key=lambda p:int(p.stem.split('-')[-1])):
                    record = load(path); identity = record['identity']; model = identity['model']
                    if index == 2:
                        require(identity['valid'] is False and 'sha256' not in identity and
                                identity['diagnostics'] == ['unused_boundary_source','unused_boundary_source'],
                                'growth_reader_original_fixture_failure_changed')
                        graphs.append(dict(model_revision=None, identity_valid=False,
                            semantic_model_validated=False, diagnostics=identity['diagnostics'],
                            model_time=record['model_time'], extra=record['extra'], missing=record['missing']))
                        continue
                    require(identity['valid'] and canonical_model_sha256(model) == identity['sha256'],
                            'growth_reader_model_identity_invalid')
                    tips = {}
                    for node in model['nodes']:
                        match = re.fullmatch(r'\$\.Dendrite([1-4])_(\d+)', node['path'])
                        if match:
                            branch, segment = map(int, match.groups()); tips[branch] = max(tips.get(branch, 0), segment)
                    require(set(tips) == {1, 2, 3, 4}, 'growth_reader_missing_dendrite')
                    expected = set()
                    for node in model['nodes']:
                        match = re.fullmatch(r'\$\.Dendrite([1-4])_(\d+)\.ExcSynapse(\d+)', node['path'])
                        if match and tips[int(match[1])] == int(match[2]) and (norm == 'Ns' or int(match[3]) == 1):
                            expected.add(node['path'][2:])
                    actual = {b['target'][2:-6] for b in model['bindings'] if b.get('kind') == 'stimulus_port' and
                              b.get('source') == 'burst' and '.ExcSynapse' in b['target'] and b['target'].endswith(':Input')}
                    extra, missing = sorted(actual-expected), sorted(expected-actual)
                    require(actual == set(record['actual']) and expected == set(record['expected']) and
                            extra == record['extra'] and missing == record['missing'],
                            'growth_reader_graph_witness_mismatch')
                    foreign = [b for b in model['bindings'] if b.get('kind') == 'stimulus_port' and b.get('source') == 'foreign']
                    require(not record['foreign_control_attached'] or len(foreign) == 1 and
                            foreign[0]['target'] == '$.Dendrite1_2.ExcSynapse1:Input', 'growth_reader_foreign_input_changed')
                    graphs.append(dict(model_revision=identity['sha256'], model_time=record['model_time'],
                        tips={str(n):v for n,v in tips.items()}, expected=len(expected), actual=len(actual), extra=extra, missing=missing))
                require(bool(graphs), 'growth_reader_graphs_missing')
                if index == 3:
                    require(graphs[-1]['extra'] == ['Dendrite1_9.ExcSynapse1'] and
                            all(not g['extra'] and not g['missing'] for g in graphs[:-1]) and not graphs[-1]['missing'],
                            'growth_reader_original_defect_not_reproduced')
                else:
                    require(all(not g['extra'] and not g['missing'] for g in graphs), 'growth_reader_unexpected_graph_defect')
                with (directory/'trace.csv').open(newline='', encoding='utf8') as stream:
                    reader = csv.reader(stream)
                    require(next(reader) == ['model_time','source_output','listener_input','foreign_output',
                                             'soma1','soma2','soma3','soma4'], 'growth_reader_trace_schema')
                    rows = [list(map(float, row)) for row in reader]
                require(rows and all(len(row) == 8 and all(math.isfinite(v) for v in row) and
                        row[1] == row[2] and row[3] == 0 for row in rows), 'growth_reader_trace_or_controls_invalid')
                require(all(abs(row[0]-(i+1)/2000.) <= 1e-10 for i,row in enumerate(rows)), 'growth_reader_trace_clock')
                previous = 0.; edges = []
                for row in rows:
                    if row[1] > 0 and previous <= 0: edges.append(row[0])
                    previous = row[1]
                observed = dict(rows=len(rows), final_time=rows[-1][0], stimulus_edges=edges,
                                positive_samples=sum(row[1] > 0 for row in rows))
                if index == 5:
                    result = load(directory/'result.json'); following = [t for t in edges if t > result['second_tip_move_model_time']]
                    require(result['schema_version'] == 2 and result['following_burst_observed'] and
                            len(graphs) == result['checkpoints'] == 6 and len(following) == 4 and
                            all(abs(a-b) <= 1e-10 for a,b in zip(following, result['following_burst_onsets'])) and
                            all(abs(following[i+1]-following[i]-dt) <= 1/2000.+1e-12 for i,dt in enumerate((.08,.16,.24))) and
                            rows[-1][0] >= following[-1]+.5-1e-10 and
                            observed['positive_samples'] == result['source_positive_samples'] and
                            abs(rows[-1][0]-result['final_model_time']) <= 1e-10,
                            'growth_reader_following_burst_or_closed_window_invalid')
                    observed['following_burst_onsets'] = following; observed['closed_after_last_stimulus'] = True
                traces[(index,norm)] = rows
                stage['normalizations'].append(dict(normalization=norm, graphs=graphs, trace=observed))
                guard()
            stages.append(stage)
        runtimes=audit_runtime_bytes(restored,4)
        require(_source_snapshot(A, q['actor_commit']) == before, 'growth_reader_actor_changed'); guard()
        receipt = dict(kind='timelearner_growth_routing_primary_independent_reader', schema_version=1,
            catalogue=q['catalogue'], members=len(bundle['members']), expanded_bytes=bundle['expanded_bytes'],
            all_primary_bytes_restored=True, stages=stages, declared_runtime_bytes_checked=runtimes,
            reused_restoration_fully_reverified=bool(reused), original_invalid_fixture_not_algorithm_proof=True,
            original_prefix_trace_equal={norm:traces[(3,norm)] == traces[(5,norm)][:len(traces[(3,norm)])] for norm in ('Ns','Rs')},
            independent_scientific_Train=False, new_Native_calls=0, scientific_verdict=None)
        write('receipt.json', receipt); ref = store_data2(O/'receipt.json', D)
        write('terminal.json', dict(execution='completed', validity='valid_independent_growth_routing_primary',
            receipt=ref, members=receipt['members'], source_files_unchanged=True, new_Native_calls=0, scientific_verdict=None))
    except BaseException as error:
        write('failure.json', dict(reason=repr(error), traceback=traceback.format_exc(), no_Native_retry=True)); raise
    finally:
        stop.set()
        if thread: thread.join(timeout=15)
        if dl: disk.release(dl['token'], note='Independent regression primary reader ended')
        if lease: pool.release(lease['token'], note='Metadata reader ended; no Native launched')


if __name__ == '__main__':
    run(sys.argv[1])

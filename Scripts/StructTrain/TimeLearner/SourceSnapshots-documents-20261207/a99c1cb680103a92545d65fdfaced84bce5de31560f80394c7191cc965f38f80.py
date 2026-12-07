"""Bounded real legacy growth routing regression and closed-result recovery.

Uses production NativeGate, actual model identities and strict source/runtime
bindings. Expected old assertion failures are defect evidence, never scientific
success. Import has no job execution side effects.
"""
from pathlib import Path
import sys, os, json, time, traceback, threading, shutil, xml.etree.ElementTree as ET
import math
import re


INHIBITION_CASES = {
    'NextSeg': (True, False, 1),
    'SegEI': (False, True, 2),
    'BothDistinct': (True, True, 2),
    'BothCoincident': (True, True, 1),
}

def run(request):
    C = Path(request).resolve(strict=True).parent
    q = json.loads((C / 'request.json').read_bytes())
    inhibition_case = q.get('inhibition_case')
    if inhibition_case is not None:
        if (type(inhibition_case) is not str or inhibition_case not in INHIBITION_CASES or q['expect_old_defect'] or
                q['test_ids'] != ['TimeLearnerLegacyGrowthRouting.Classic'+mode+inhibition_case
                                  for mode in ('Ns', 'Rs')]):
            raise ValueError('legacy_growth_inhibition_declaration')
    B, A, S, W = map(Path, [q[k] for k in ('base', 'actor', 'sdk_source', 'primary_output')])
    O = B / 'readbacks' / q['job_id']
    assert not O.exists() and (not W.exists())
    O.mkdir()
    W.mkdir(parents=True)
    log = (O / 'worker.log').open('x', encoding='utf8', buffering=1)
    sys.stdout = sys.stderr = log
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(A))
    from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate, supported_specification, audit_junit
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
    from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    pool = disk = lease = dl = thread = None
    stop = threading.Event()
    errors = []
    groups = []
    begun = time.monotonic()

    def require(v, r):
        if not v:
            raise ValueError(r)

    def write(n, v):
        return write_json_record(O / n, v, output_root=O)

    def guard():
        require(not errors and time.monotonic() - begun < q['maximum_wall_seconds'] and (not (C / 'cancel.request').exists()), 'legacy_growth_monitor_or_cancel')
        require(shutil.disk_usage(B).free >= 8 * 1024 ** 3 and _allocated_output_bytes(O) <= 32 * 1024 ** 2, 'legacy_growth_metadata_limit')
        require(shutil.disk_usage(W).free >= 32 * 1024 ** 3 and _allocated_output_bytes(W) <= q['maximum_primary_bytes'], 'legacy_growth_primary_limit')
        if lease:
            pool.heartbeat(lease['token'], ttl_seconds=1200)
        if dl:
            disk.heartbeat(dl['token'], ttl_seconds=1200)
    try:
        require(file_record(C / 'worker.py')['sha256'] == q['worker_sha256'] and
                file_record(C / 'controller.py')['sha256'] == q['controller_sha256'] and
                file_record(Path(__file__).resolve())['sha256'] == q['controller_sha256'],
                'legacy_growth_control_changed')
        P = Path(q['runtime_manifest']['path'])
        require(file_record(P) == q['runtime_manifest'], 'legacy_growth_manifest_changed')
        runtime = json.loads(P.read_bytes())
        verify_runtime(runtime)
        require(source_closure(S) == runtime['source_closure'], 'legacy_growth_runtime_sources')
        if q['runtime_scope'] == 'additional_fixture':
            require(runtime['additional_fixture_Git'] == q['fixture_Git'], 'legacy_growth_additional_fixture_mismatch')
        elif q['runtime_scope'] == 'full_sdk':
            require(q['fixture_Git']['path'] == 'Tests/Integration/Libraries/Test_PulseLib_LegacyGrowthRouting.cpp' and runtime['source_closure']['root']['head'] == q['sdk_root_commit'] == q['fixture_Git']['commit'] and (file_record(S / q['fixture_Git']['path'])['sha256'] == q['fixture_Git']['sha256']), 'legacy_growth_full_SDK_fixture_mismatch')
        else:
            require(False, 'legacy_growth_runtime_scope')
        before = _source_snapshot(S, q['sdk_root_commit'])
        actor_before = _source_snapshot(A, q['actor_commit'])
        require(shutil.disk_usage(W).free >= 32 * 1024 ** 3 + q['maximum_primary_bytes'], 'legacy_growth_disk_admission')
        pool = Reservations.open_existing(B / 'resource-reservations.sqlite3')
        disk = Reservations.open_existing(B / 'resource-reservations-cadence-os.sqlite3')
        resources = [dict(path=str(p), access=a) for p, a in [(A, 'read'), (S, 'read'), (C, 'read'), (Path(runtime['executable']['path']).parent, 'read'), (O, 'write')]]
        if q.get('existing_native_output'):
            resources += [dict(path=q['existing_native_output'], access='read'), dict(path=str(Path(q['existing_native_gate']['path']).parent), access='read')]
        lease = pool.reserve(q['job_id'], resources, ttl_seconds=1200, demands=dict(slots=1, memory_bytes=5 * 1024 ** 3, disk_bytes=32 * 1024 ** 2))
        dl = disk.reserve(q['job_id'], [dict(path=str(W), access='write')], ttl_seconds=1200, demands=dict(disk_bytes=q['maximum_primary_bytes']))
        write('reservations.json', dict(main=lease, primary=dl))
        write('owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(') ', 1)[1].split()[19], boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), unit=q['unit']))

        def watch():
            while not stop.wait(10):
                try:
                    guard()
                except BaseException as e:
                    errors.append(repr(e))
                    for g in groups:
                        p = g / 'cancel.request'
                        if g.exists() and (not p.exists()):
                            p.write_text('owned regression monitor: ' + repr(e), 'utf8')
                    return
        thread = threading.Thread(target=watch, daemon=True)
        thread.start()
        guard()
        spec = dict(kind='timelearner_native_test_gate', schema_version=6, runtime_manifest=str(P), source_root=str(S), expected_test_ids=q['test_ids'], maximum_wall_seconds=1500, asan_options='', cooperative_runtime_capture=True, process_limits=dict(memory_bytes=4 * 1024 ** 3, tasks=64), data_inputs=[], artifact_directories={k: 'artifact-' + str(i) for i, k in enumerate(sorted(ARTIFACT_ENVIRONMENT))})
        require(supported_specification(spec), 'legacy_growth_gate_schema')
        if q.get('existing_native_output'):
            output = Path(q['existing_native_output'])
            record = q['existing_native_gate']
            require(file_record(Path(record['path'])) == record, 'legacy_growth_existing_gate_changed')
            groups.append(output / 'process/contained')
            require(inspect(groups[0])['all_processes_closed'], 'legacy_growth_existing_group_live')
            gate = json.loads(Path(record['path']).read_bytes())
            new_native_calls = 0
            require(json.loads((output / 'runtime.json').read_bytes()) == runtime and json.loads((output / 'result.json').read_bytes()) == gate, 'legacy_growth_existing_runtime_or_gate_mismatch')
            original_spec = json.loads((output / 'specification.json').read_bytes())
            require(original_spec['expected_test_ids'] == q['test_ids'] and original_spec['source_root'] == str(S), 'legacy_growth_existing_specification_mismatch')
        else:
            write_json_record(W / 'native-specification.json', spec, output_root=W)
            output = W / 'regression'
            groups.append(output / 'process/contained')
            gate = run_native_gate(W / 'native-specification.json', output)
            new_native_calls = 1
        write('native-result.json', gate)
        require(audit_junit(output / 'native.xml', q['test_ids'], full_names=True) == gate['inventory'], 'legacy_growth_junit_changed')
        require(inspect(groups[0])['all_processes_closed'] and gate['validity'] == 'valid' and (gate['inventory']['expected'] == gate['inventory']['observed'] == 2), 'legacy_growth_gate_incomplete')
        rows = []
        for mode in ['Ns', 'Rs']:
            primary = output / 'native/legacy-growth-routing' / (mode + ('-'+inhibition_case if inhibition_case else ''))
            witnesses = []
            for p in sorted(primary.glob('routing-*.json'), key=lambda p: int(p.stem.split('-')[-1])):
                v = json.loads(p.read_bytes())
                identity = v['identity']
                require(identity['kind'] == 'semantic_model_identity' and identity['schema_version'] == 2 and (identity['model']['schema_version'] == 2), 'legacy_growth_unknown_identity_schema')
                require(identity['valid'] and canonical_model_sha256(identity['model']) == identity['sha256'], 'legacy_growth_invalid_model')
                actual = {x['target'][2:-6] for x in v['identity']['model']['bindings'] if x.get('kind') == 'stimulus_port' and x.get('source') == 'burst' and ('.ExcSynapse' in x['target']) and x['target'].endswith(':Input')}
                require(actual == set(v['actual']) and set(v['extra']) == actual - set(v['expected']) and (set(v['missing']) == set(v['expected']) - actual), 'legacy_growth_witness_graph_disagrees')
                witness=dict(record=file_record(p), model_time=v['model_time'], model_revision=v['identity']['sha256'], expected=len(v['expected']), actual=len(actual), extra=v['extra'], missing=v['missing'])
                if inhibition_case:
                    next_segment, segment_ei, delta = INHIBITION_CASES[inhibition_case]
                    tips = set()
                    for target in v['expected']:
                        match = re.fullmatch(r'Dendrite([1-4])_([1-9][0-9]*)\.ExcSynapse[1-9][0-9]*', target)
                        require(match is not None, 'legacy_growth_expected_tip_path')
                        tips.add(tuple(map(int, match.groups())))
                    require(len(tips)==4 and {i for i,_ in tips}=={1,2,3,4}, 'legacy_growth_expected_tip_inventory')
                    expected_inhibitory={'Dendrite'+str(i)+'_'+str(length+offset)+'.InhSynapse1'
                        for i,length in tips for offset in ({1} if next_segment else set()) | ({delta} if segment_ei else set())}
                    actual_inhibitory={x['target'][2:-6] for x in identity['model']['bindings']
                        if x.get('kind')=='stimulus_port' and x.get('source')=='burst' and
                           '.InhSynapse' in x['target'] and x['target'].endswith(':Input')}
                    require(expected_inhibitory==actual_inhibitory==set(v['inhibitory_expected'])==set(v['inhibitory_actual']),
                            'legacy_growth_inhibitory_witness_graph_disagrees')
                    witness.update(inhibitory_expected=sorted(expected_inhibitory),inhibitory_actual=sorted(actual_inhibitory))
                elif 'inhibitory_actual' in v:
                    require(not v['inhibitory_actual'] and not v['inhibitory_expected'] and
                            not any(x.get('kind')=='stimulus_port' and x.get('source')=='burst' and
                                    '.InhSynapse' in x.get('target','') for x in identity['model']['bindings']),
                            'legacy_growth_off_inhibitory_witness')
                witnesses.append(witness)
            require(witnesses, 'legacy_growth_no_actual_witnesses')
            if q['expect_old_defect']:
                require(any((v['extra'] and (not v['missing']) for v in witnesses)), 'legacy_growth_expected_defect_not_observed')
                case = next((c for c in ET.parse(output / 'native.xml').getroot().iter('testcase') if c.get('name') == 'Classic' + mode))
                failure = case.find('failure')
                require(failure is not None and 'growth_routing_stale_or_missing_generator_input' in ''.join(failure.itertext()), 'legacy_growth_unrelated_assertion_failure')
            else:
                require(all((not v['extra'] and (not v['missing']) for v in witnesses)) and (primary / 'result.json').is_file(), 'legacy_growth_corrected_observation_not_complete')
                result = json.loads((primary / 'result.json').read_bytes())
                require(result['kind'] == 'actual_legacy_growth_routing_regression' and result['schema_version'] in ((3,4) if inhibition_case else (2,3)) and (result['normalization'] == mode) and (result['ordinary_scheduler'] is True) and (result['two_tip_moves_observed'] is True) and (result['external_listener_preserved'] is True) and (result['foreign_input_preserved'] is True) and (result['checkpoints'] == len(witnesses)) and (type(result['source_positive_samples']) is int) and (result['source_positive_samples'] > 0) and (result['new_scientific_Train_credit'] is False) and (result['scientific_verdict'] is None), 'legacy_growth_result_schema_or_scope')
                if inhibition_case:
                    next_segment,segment_ei,delta=INHIBITION_CASES[inhibition_case]
                    excursions=result['inhibitory_output_excursions']
                    require(result['inhibition_case']==inhibition_case and result['next_segment_inhibition'] is next_segment and
                            result['segment_ei'] is segment_ei and result['segment_ei_delta']==delta and
                            type(excursions) is dict and excursions and all(type(v) in (int,float) and
                            math.isfinite(v) and v>1e-12 for v in excursions.values()), 'legacy_growth_inhibitory_response_scope')
                    if q.get('frozen_following_probe') or result['schema_version']==4:
                        require(result['schema_version']==4 and result['frozen_following_probe'] is True and
                                result['control_stop_kind']=='external_stop_after_second_tip_move' and
                                result['training_convergence_certified'] is False and
                                result['frozen_model_revision']==result['final_model_revision']==witnesses[-1]['model_revision'] and
                                set(result['frozen_inhibitory_targets'])==set(witnesses[-1]['inhibitory_actual'])==
                                set(result['frozen_inhibitory_output_excursions']) and
                                all(type(v)in(int,float)and math.isfinite(v)and v>1e-12
                                    for v in result['frozen_inhibitory_output_excursions'].values()) and
                                (primary/'inhibitory-probe.csv').is_file(), 'legacy_growth_frozen_probe_scope')
                elif result['schema_version']==3:
                    require(result['inhibition_case']=='Off' and result['next_segment_inhibition'] is False and
                            result['segment_ei'] is False and result['segment_ei_delta']==1 and
                            result['inhibitory_output_excursions']=={}, 'legacy_growth_off_result_scope')
                onsets=result['following_burst_onsets'];moved=result['second_tip_move_model_time'];end=result['final_model_time']
                require(type(onsets) is list and len(onsets)==4 and all(type(v) in (int,float) and math.isfinite(v) for v in [moved,end,*onsets]) and result['following_burst_observed'] is True and moved<onsets[0] and end>=onsets[-1]+.5 and all(abs(onsets[i]-onsets[i-1]-[.08,.16,.24][i-1])<=.0005+1e-12 for i in range(1,4)), 'legacy_growth_real_following_burst_incomplete')
            row=dict(normalization=mode, witnesses=witnesses)
            if not q['expect_old_defect']:row.update(result=result,result_file=file_record(primary/'result.json'))
            rows.append(row)
        require(gate['assertion_status'] == ('failed' if q['expect_old_defect'] else 'passed'), 'legacy_growth_assertions_disagree')
        require(_source_snapshot(S, q['sdk_root_commit']) == before and _source_snapshot(A, q['actor_commit']) == actor_before, 'legacy_growth_sources_changed')
        guard()
        terminal=dict(execution='completed', validity='confirmed_old_legacy_growth_defect' if q['expect_old_defect'] else 'accepted_corrected_legacy_growth_routing', cases=rows, all_processes_closed=True, new_Native_calls=new_native_calls, new_scientific_Train_credit=False, scientific_verdict=None)
        if inhibition_case:terminal['inhibition_case']=inhibition_case
        write('terminal.json', terminal)
    except BaseException as e:
        write('failure.json', dict(reason=repr(e), traceback=traceback.format_exc(), no_automatic_Native_retry=True))
        raise
    finally:
        stop.set()
        if thread:
            thread.join(timeout=15)
        closure = []
        for g in groups:
            try:
                closure.append(dict(path=str(g), state=inspect(g)))
            except BaseException as e:
                closure.append(dict(path=str(g), error=repr(e)))
        closed = all((v.get('state', {}).get('all_processes_closed') is True for v in closure))
        write('final-closure.json', dict(groups=closure, all_processes_closed=closed))
        if closed:
            if dl:
                disk.release(dl['token'], note='Exact regression Native groups closed')
            if lease:
                pool.release(lease['token'], note='Exact regression Native groups closed; expected old failure not scientific success')
if __name__ == '__main__':
    run(sys.argv[1])

"""Two actual 2000 Hz cold receiver measurements before scientific Train.

Keep the four-input cold graph. Characterize its first response before the
second actual source event; no later pulse, tolerance change or Train is used.
"""
import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import time
import traceback

BASE = Path('/home/user/dendr-timelearner2')
HOST = Path('/home/user/timelearner-refactor')
PRIMARY = Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
GIB = 1024**3


def write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False); stream.write('\n')


def run(controls):
    controls = Path(controls).resolve(strict=True); q = json.loads((controls/'request.json').read_bytes())
    assert sys.platform == 'linux' and controls.parent == BASE/'controls'
    assert q['kind'] == 'dendr_timelearner2_receiver_resolution' and q['schema_version'] in (1, 2)
    assert q['job_id'] == controls.name and q['unit'] == 'dendr-timelearner2-'+controls.name
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    assert Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2].endswith('/'+q['unit']+'.service')
    sdk = BASE/'sdk/native-sdk-20261207-a4'; old = BASE/'readbacks/native-sdk-20261207-a4'
    sys.dont_write_bytecode = True; sys.path.insert(0, str(sdk))
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require, number
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record, snapshot, applied_loader_environment
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.contained_runner import execute
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
    from Scripts.StructTrain.TimeLearner.operational_diagnostics import permits_positive_audit
    from Scripts.StructTrain.TimeLearner.native_characterization import validate_job, audit_execution
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
    context = ArchiveContext(PRIMARY, 'dendr-timelearner2', q['archive_id'], q['storage_id'], 'primary'); context.checked()
    before = source_closure(sdk); require(before == load(old/'source-before.json'), 'receiver_resolution_old_sdk_changed')
    reader_path = controls/'dendr_receiver.py'; require(file_record(reader_path)['sha256'] == q['reader_sha256'], 'receiver_resolution_reader_changed')
    spec = importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.dendr_receiver', reader_path)
    reader = importlib.util.module_from_spec(spec); spec.loader.exec_module(reader)
    output = BASE/'readbacks'/q['job_id']; require(not output.exists(), 'receiver_resolution_new_output')
    require(shutil.disk_usage(BASE).free >= 18*GIB, 'receiver_resolution_initial_floor')
    output.mkdir(); registry = Reservations.open_existing(HOST/'resource-reservations.sqlite3'); lease = None; cases = []; rows = []
    previous = None
    if q['schema_version'] == 2:
        require(q['previous_job'] == 'receiver-resolution-20261207-a1', 'receiver_resolution_resume_scope')
        previous = BASE/'readbacks'/q['previous_job']
        require(file_record(previous/'failure.json')['sha256'] == q['previous_failure_sha256'] and
                load(previous/'native-closures.json')['all_processes_closed'], 'receiver_resolution_previous_not_closed')
    last = [0.]
    def monitor(state=None):
        if time.monotonic()-last[0] < 10:return
        require(shutil.disk_usage(BASE).free >= 16*GIB, 'receiver_resolution_disk_floor')
        if lease:registry.heartbeat(lease['token'], ttl_seconds=7200)
        last[0] = time.monotonic()
    try:
        resources = [dict(path=str(p), access=a) for p,a in
            ((controls, 'read'), (sdk, 'read'), (old, 'read'), (BASE/'runtime/native-sdk-20261207-a4', 'read'),
             (PRIMARY/'build-cache/native-sdk-20261207-a4', 'read'), (output, 'write'))]
        if previous:resources.append(dict(path=str(previous), access='read'))
        lease = registry.reserve('dtl2-'+q['job_id'], resources,
            ttl_seconds=7200, demands=dict(slots=1, memory_bytes=6*GIB, disk_bytes=2*GIB))
        write(output/'reservation.json', lease); write(output/'owner.json', lease['owner'])
        runtime = snapshot(sdk, BASE/'runtime/native-sdk-20261207-a4/NeuroModelerConsole',
            BASE/'runtime/native-sdk-20261207-a4/NeuroModelerConsole.ini', PRIMARY/'build-cache/native-sdk-20261207-a4/CMakeCache.txt')
        write(output/'runtime.json', runtime); write(output/'cli.json', inspect_native_cli(runtime, ['probe']))
        (output/'input').mkdir()
        for method, kernel_id in [('classic','independent_c1000pf'), ('branch','branch_c1000pf')]:
            kernel, archive = reader.receiver(PRIMARY/'historical-input-cache/receiver-kernels-20261129-v1', kernel_id, context)
            case_id = 'dtl2_'+method+'_span480_c1000pf_ns_canonical_b128_b-f2000'
            source = PRIMARY/'incoming/numerical-admission-20261207-a1'; index=load(source/'index.json'); row=index['cases'][case_id]
            require(file_record(source/'index.json')['sha256'] == q['numerical_index_sha256'], 'receiver_resolution_cold_index_changed')
            original = source/row['path']; binding=file_record(original)
            require((binding['size'],binding['sha256']) == (row['bytes'],row['sha256']), 'receiver_resolution_cold_job_changed')
            cold = load(original); require(cold['profile_archives'] == [archive] and cold['configuration']['model']['inputs'] ==
                [dict(attachment=1, synapses=1, resistance=86e6)]*4, 'receiver_resolution_not_canonical_four_input_profile')
            probe = dict(run_id=q['job_id'], trial_id=method+'/first-response', sample_id='matrix_0',
                protocol_revision='dendr-timelearner2-cold-receiver-resolution-v1', input_index=0,
                duration=1.5, maximum_sample_gap=.0005, minimum_amplitude=1e-6, maximum_samples=3001,
                record_spikes=False, peak_selection='isolated_window', window=dict(begin=.009, end=.070))
            job = dict(kind='timelearner_native_probe_job', schema_version=1, owner_class=cold['owner_class'],
                implementation_id=cold['implementation_id'], model=cold['configuration']['model'], profile_archives=[archive],
                stimulus_profile=cold['configuration']['stimulus_profile'], probe=probe,
                maximum_model_ticks=3020, maximum_wall_seconds=900.)
            job['sha256']=digest(job); validate_job(job)
            reused = previous is not None and method == 'classic'
            if reused:
                case=previous/'source-primary/cases/classic'; prior_job=load(case/'native/job.json')
                expected=json.loads(json.dumps(job));expected['probe']['run_id']=q['previous_job'];expected.pop('sha256');expected['sha256']=digest(expected)
                require(prior_job == expected and load(previous/'input/classic.json') == prior_job,
                        'receiver_resolution_reused_job_changed')
                state=inspect(case/'process/contained');require(state['all_processes_closed'], 'receiver_resolution_reused_group_live')
                process=load(case/'process/result.json');require(process['runtime_fingerprint']==runtime['runtime_fingerprint'], 'receiver_resolution_reused_runtime_changed')
                write(output/'reused-classic-proof.json',dict(source=str(case),fresh_closure=state,job_sha256=prior_job['sha256']))
            else:
                path=output/'input'/(method+'.json'); write(path,job)
                case=output/'source-primary/cases'/method;case.mkdir(parents=True);cases.append(case)
                with applied_loader_environment(runtime):
                    process=execute(runtime,['--app-ini',runtime['app_ini']['path'],'--timelearner-probe',str(path),
                        '--timelearner-output',str(case/'native')],Path(runtime['executable']['path']).parent,case/'process',
                        maximum_wall_seconds=900,memory_bytes=4*GIB,tasks=128,cooperative_capture=True,monitor=monitor)
            require(process['execution']=='completed' and process['runtime_provenance']=='loaded_files_captured' and
                process['ownership_scope']=='bound_cgroup' and process['all_processes_closed'] and
                permits_positive_audit(case/'process',process.get('operational_diagnostics')), 'receiver_resolution_native_not_verified')
            audit=audit_execution(case/'native');packet=load(case/'native/probe_trial_1.json');observation=packet['observation']
            require(audit['observation_valid'] and observation['complete'] and len(observation['stimuli'])==4,
                    'receiver_resolution_incomplete_cold_response')
            actual=observation['specification'];baseline=actual['baseline'][0]
            with (case/'native/probe_trial_1.csv').open(newline='') as stream:data=list(csv.reader(stream))
            samples=[[number(float(v)) for v in row] for row in data[1:]]
            first,second=[e['time'] for e in observation['stimuli'][:2]]
            isolated=[r for r in samples if first<=r[0]<second-.0005];peak=max(range(len(isolated)),key=lambda i:isolated[i][2]-baseline)
            height=isolated[peak][2]-baseline;half=height/2;left=right=peak
            while left>0 and isolated[left][2]-baseline>=half:left-=1
            while right+1<len(isolated) and isolated[right][2]-baseline>=half:right+=1
            require(0<=left<peak<right<len(isolated) and isolated[left][2]-baseline<half and isolated[right][2]-baseline<half,
                    'receiver_resolution_half_width_not_isolated')
            def crossing(a,b):
                x,y=isolated[a],isolated[b];return x[0]+(half-(x[2]-baseline))*(y[0]-x[0])/(y[2]-x[2])
            width=crossing(right-1,right)-crossing(left,left+1);sample_support=sum(r[2]-baseline>=half for r in isolated)
            tolerance=kernel['soma_features'][0]['suggested_sync_tolerance_s']
            admitted=2*.0005<=tolerance and sample_support>=3
            result=dict(method=method,frequency_hz=2000,kernel_id=kernel_id,source_kernel_frequency_hz=20000,
                actual_first_onset=first,actual_second_onset=second,amplitude=height,fwhm_s=width,half_maximum_samples=sample_support,
                fixed_sync_tolerance_s=tolerance,declared_maximum_pair_quantization_s=.001,
                resolution_rule='2dt_le_fixed_sync_and_at_least_three_half_maximum_samples',resolution_admitted=admitted,
                interpolation_used_for_width_only=True,native_timestamps_changed=False,training_started=False,native_audit=audit,
                reused_native_case=str(case) if reused else None)
            write(output/(method+'-resolution.json'),result);rows.append(result);verify_runtime(runtime)
        require(source_closure(sdk)==before,'receiver_resolution_sdk_changed')
        write(output/'terminal.json',dict(kind='dendr_timelearner2_receiver_resolution_result',schema_version=1,
            execution='completed',validity='valid',cases=rows,all_declared_profiles_admitted=all(r['resolution_admitted'] for r in rows),
            source_profiles_unchanged=True,scientific_trains=0,primary_publication='pending',scientific_verdict=None))
    except BaseException as error:
        write(output/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
    finally:
        states=[];closed=True
        for case in cases:
            p=case/'process/contained'
            if not (p/'request.json').exists():continue
            state=inspect(p);closed=closed and state['all_processes_closed'];states.append(dict(output=str(case),state=state))
        write(output/'native-closures.json',dict(all_processes_closed=closed,cases=states))
        if lease and closed:registry.release(lease['token'],note='Both cold receiver native groups and independent reads closed')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('controls',type=Path);run(parser.parse_args().controls)

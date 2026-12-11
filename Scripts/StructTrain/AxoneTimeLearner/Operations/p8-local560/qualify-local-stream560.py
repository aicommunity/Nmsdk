"""Read all paired windows and batches of four retained local P5 histories.

Also compare the complete managed50 reading before/after common-code extraction.
No new Native, model, Train/Cal/Test or claims.
"""
import ast
import copy
import json
import math
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OWN=C/'p8-local560-source-01'
OUT=D/'Reviews/p8-local-stream560-qualification-01'
JOB=C/'p8-local560-job-01'
ACCEPTED=D/'Reviews/p8-local-feedback548-qualification-01'
SOURCE548='7288955e524f18eebb99948836e176a5f0365d7a'
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_local560_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_local560_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)




def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_local560_source' and len(own['files'])==8,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_local_stream560_qualification',schema_version=1,node='AQUA3060',
        actual_source_attempt='p5-local-span50-full-0a8795fa-01',qualified_source548_root=SOURCE548,
        local_histories=4,actual_local_windows=512,actual_learning_batches=480,managed_regression_windows=19,
        explicit_report_profile='legacy_P5_without_peer_transitions_v1',withheld_journal_format_controls=4,
        dynamic_teacher_state_is_not_a_static_parameter=True,original558_failure_preserved=True,
        explicit_capture_profile='legacy_P5_dense_events_only_v1',original559_failure_preserved=True,
        positive_checks=9,actual_fault_controls=28,total_checks=37,maximum_output_bytes=64*MIB,
        Native_allowed=False,models_allowed=False,compiler_allowed=False,new_claims_allowed=False,new_reservations_allowed=False,
        new_P8_local_Train_attested=False,current_P8_coordinator_cleanup_execution_attested=False,full_P8_accepted=False,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=14400)),'published_scope')
    sys.path.insert(0,str(SDK));return own,p


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,
        new_claims_created=False,new_reservations_created=False,new_P8_local_Train_attested=False,
        current_P8_coordinator_cleanup_execution_attested=False,full_P8_accepted=False)
    try:
        own,p=declaration();need(shutil.disk_usage(D).free>8*GIB+p['maximum_output_bytes'],'bounded_derivative_space')
        failed559=D/'Reviews/p8-local-stream559-qualification-01';f559=read(failed559/'verification.json');c559=read(failed559/'owner.json')
        need(f559['complete'] is False and f559['finished'] is True and "KeyError: 'source_events'" in f559['error'] and
            c559['all_processes_closed'] is True and c559['returncode']==1 and
            c559['process_times']['creation_filetime']=='134414324233214623' and
            c559['process_times']['exit_filetime']=='134414324365296624' and
            c559==read(C/'p8-local559-job-01/result.json'),'preserved_specific_closed559_legacy_capture_difference')
        previous=D/'Reviews/p8-local-stream558-qualification-01';failed=read(previous/'verification.json');closed=read(previous/'owner.json')
        need(failed['complete'] is False and failed['finished'] is True and "KeyError: 'StateGeneration'" in failed['error'] and
            closed['all_processes_closed'] is True and closed['returncode']==1 and
            closed['process_times']['creation_filetime']=='134414322162925823' and
            closed['process_times']['exit_filetime']=='134414322284610320' and
            closed==read(C/'p8-local558-job-01/result.json'),'preserved_specific_closed558_static_state_boundary_failure')
        phase=D/'Reviews/p8-local-journal557-qualification-01';phaseproof=phase/'verification.json'
        need(record(phaseproof)==dict(bytes=910,sha256='a147a5abc56307e21524cf46f8befacf1a07f1e4c2b504402e250ea272a1cf0c') and
            read(phaseproof)['complete'] is True and natural(read(phase/'owner.json')),'accepted_whole_phase557')
        entry=C/'p8-reading526-source-01/read-first-evaluation-window526.py'
        need(entry.read_bytes()==blob('921f02ef08c6aa6e7721d0f2a74792eb8f70839b',
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-reading526/read-first-evaluation-window526.py'),'qualified526_context')
        prefix=load('P8_local560_qualified526',entry);prefix.reader_context();sys.path.insert(0,str(OWN))
        source_dir=C/'p8-feedback548-source-01'
        for name,scope in [('qualify-local-feedback548.py','Operations/p8-feedback548/qualify-local-feedback548.py'),
            ('Seal-Server15Attempt.py','Seal-Server15Attempt.py')]:
            need((source_dir/name).read_bytes()==blob(SOURCE548,'Scripts/StructTrain/AxoneTimeLearner/'+scope),'accepted548_exact_helpers')
        source=load('P8_local560_source548',source_dir/'qualify-local-feedback548.py')
        p5sealer=load('P8_local560_sealer548',source_dir/'Seal-Server15Attempt.py')
        parent=load('p8_scientific_parent_reading',OWN/'p8_scientific_parent_reading.py')
        local=load('p8_local_train_reading',OWN/'p8_local_train_reading.py')
        feedback=load('p8_local_feedback_reading',OWN/'p8_local_feedback_reading.py')
        from contextlib import redirect_stdout
        import io
        from types import SimpleNamespace
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
        before_sdk=source_closure(SDK)
        args=SimpleNamespace(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',maximum_bytes=4*GIB,maximum_files=20000,
            verify_pointer=D/'Seals/p5-local-span50-full-0a8795fa-01/pointer.archive.json')
        with redirect_stdout(io.StringIO()):p5sealer.verify(args)
        accepted=read(ACCEPTED/'actual-feedback-checks.json');results=[];faults=[];withheld=[]
        old_core=['tick','time','source']+['path'+str(i) for i in range(1,5)]+['soma'+str(i) for i in range(1,5)]+['lt_input','lt_decision','lt_output','neuron_output']
        new_core=['tick','time','source']+['R01_terminal'+str(i) for i in range(4)]+['R01_soma'+str(i) for i in range(4)]+['R01_lt_input','R01_output','R01_lt_output','R01_lt_potential']
        old_feedback=['tick','time','feedback_origin']+['feedback'+str(i) for i in range(1,5)]
        new_feedback=['tick','time','feedback_origin']+['feedback'+str(i) for i in range(4)]
        for saved in accepted['positive_windows']:
            path=Path(saved['source_study']['path']);need(record(path)=={k:saved['source_study'][k] for k in ('bytes','sha256')},'same_original_study')
            study=read(path);folder=path.parent;rows={v['path']:v for v in study['artifacts']}
            condition=json.loads(source.payload(folder,rows['condition.json']));report=json.loads(source.payload(folder,rows['training.json.zlib']))
            entries=[v for v in study['index'] if v['phase']=='Train'];need(len(entries)==128,'all128_retained_training_windows')
            first=json.loads(source.payload(folder,entries[0]['evidence']));target=dict(receiver_id='R01',
                original_row=dict(isi_s=condition['source_isi_s'],expected_source_ticks=condition['expected_source_ticks']),
                teacher_first_isi_s=condition['teacher_first_isi_s'],learning_presentations=120,maximum_presentations=128,
                plasticity_enabled=condition['plasticity_enabled'])
            method=('teacher_' if condition['method']=='physical_teacher' else 'activity_')+('plastic' if condition['plasticity_enabled'] else 'frozen')
            fixture_condition=dict(schedule='complete_sessions',training_binding=dict(method=method,receiver_targets=[target],
                physical_and_algorithm_parameters=dict(initial_delay_ticks=condition['initial_delay_ticks'],rule=condition['rule'],tolerances=condition['tolerances'])))
            initial=dict(tree_sha256=first['identity']['tree_sha256'],source_model_sha256=digest(first['identity']['source']),
                recipients=[dict(receiver_id='R01',model_sha256=first['identity']['receiver_sha256'],threshold=parent.threshold(first['receiver_model_identity'])[0])])
            output=OUT/saved['case_id'];output.mkdir(exist_ok=False)
            stream=local.LocalTrainStream(fixture_condition,initial,output,{'R01':report},report_schema_profile=p['explicit_report_profile'],
                capture_metadata_profile=p['explicit_capture_profile'])
            for ordinal,index in enumerate(entries):
                need(index['id']=='train'+str(ordinal),'exact_original_order')
                for row in (index['trace'],index['feedback_trace'],index['evidence']):need(rows[row['path']]==row,'all_bound_original_artifacts')
                value=json.loads(source.payload(folder,index['evidence']));value['receiver_id']='R01'
                raw,core_tokens=source.adapt(source.payload(folder,index['trace']),old_core,new_core,list(range(12))+[14,13,12])
                back,back_tokens=source.adapt(source.payload(folder,index['feedback_trace']),old_feedback,new_feedback,list(range(7)))
                fixture=output/('frame'+str(ordinal));fixture.mkdir(exist_ok=False)
                reference=dict(samples=30001,dense=source.framed(fixture,'physical.csv.qcf',raw),feedback=source.framed(fixture,'feedback.csv.qcf',back))
                value['traces']=reference;stream.consume(fixture,value)
                if ordinal==0:
                    def reject(label,operation):
                        try:operation()
                        except ValueError as error:faults.append(dict(case_id=saved['case_id'],field=label,rejected=True,reason=str(error)))
                        else:raise ValueError('P8_local560_actual_fault_accepted_'+label)
                    def trial(change_condition=None,change_report=None,change_value=None):
                        cp,rp,vp=copy.deepcopy(fixture_condition),copy.deepcopy(report),copy.deepcopy(value)
                        if change_condition:change_condition(cp)
                        if change_report:change_report(rp)
                        if change_value:change_value(vp)
                        trial_dir=output/('fault'+str(len(faults)));trial_dir.mkdir(exist_ok=False)
                        test=local.LocalTrainStream(cp,initial,trial_dir,{'R01':rp},report_schema_profile=p['explicit_report_profile'],
                            capture_metadata_profile=p['explicit_capture_profile'])
                        test.consume(fixture,vp)
                    def current_requires_tables():
                        class CurrentCaptureGuard(parent.PhysicalTrainStream):
                            method_names=local.LocalTrainStream.method_names
                        output_current=output/'current-tables-guard';output_current.mkdir(exist_ok=False)
                        current=CurrentCaptureGuard(fixture_condition,initial,output_current);current.consume(fixture,value)
                    reject('current_capture_requires_serialized_native_event_tables',current_requires_tables)
                    reject('wrong_feedback_mode',lambda:trial(change_condition=lambda c:c['training_binding'].update(method='activity_plastic' if method.startswith('teacher_') else 'teacher_plastic')))
                    def wrong_route(r):
                        image=r['feedback_context']['routes'][0];nodes={n['path']:n for n in image['model']['nodes']}
                        nodes['$']['parameters']['DelayTime']['data']['value']=struct.pack('>d',.00205).hex();image['sha256']=digest(image['model'])
                    reject('typed_route_delay',lambda:trial(change_report=wrong_route))
                    def wrong_fixed(v):
                        nodes={n['path']:n for n in v['tree_model_identity']['model']['nodes']}
                        nodes['$.Leaf4.Delay1']['parameters']['DelayTime']['data']['value']=struct.pack('>d',41/20000).hex()
                        v['tree_model_identity']['sha256']=digest(v['tree_model_identity']['model']);v['identity']['tree_sha256']=v['tree_model_identity']['sha256']
                    reject('fixed_reference_delay',lambda:trial(change_value=wrong_fixed))
                    reject('missing_feedback_stream',lambda:trial(change_value=lambda v:v['traces'].pop('feedback')))
                if ordinal==4:
                    before=stream.feedback['R01'][-1];declared=stream.parameters['R01'];start=math.ceil(declared['teacher_first_isi_s']*20000)
                    kwargs=dict(mode=declared['feedback_mode'],teacher_events=dict(rising=[start],falling=[start+20]) if declared['feedback_mode']=='physical_teacher' else None,
                        rules=declared['rules'],event_journal=None,plastic_phase=True,feedback_delay_ticks=40)
                    absent=feedback.read_feedback_window(fixture,reference,['R01'],'R01',**kwargs,allow_unrecorded_terminal_events=True)
                    need(all(math.isclose(a,b,rel_tol=3e-11,abs_tol=2e-13) for a,b in zip(absent['increments_s'],before['increments_s'])) and
                        absent['recorded_local_journal_attested'] is False,'explicit_withheld_journal_fixture_preserves_all_measured_increments')
                    withheld.append(dict(case_id=saved['case_id'],reading=absent,fixture_withheld_existing_native_journal=True,original_journal_preserved=True))
                    reject('missing_journal_without_explicit_policy',lambda:feedback.read_feedback_window(fixture,reference,['R01'],'R01',**kwargs))
                for name in ('physical.csv.qcf','feedback.csv.qcf'):
                    file=fixture/name;need(file.parent.resolve()==fixture.resolve() and not file.is_symlink() and not file.is_junction(),'own_verified_format_fixture_only');file.unlink()
                fixture.rmdir()
            checked=stream.finish_session('R01')
            corrupted=copy.deepcopy(report);corrupted['journal'][0]['purpose']='LocalPlasticity'
            from p8_local_journal_reading import audit_journal
            reject('phase_journal_disagrees_with_all_measured_windows',lambda:audit_journal(corrupted,stream.local_captures['R01'],
                parent.ordered_paths(['R01'],'R01'),stream.parameters['R01'],digest(condition['source_isi_s']),schema_profile=p['explicit_report_profile']))
            results.append(dict(case_id=saved['case_id'],source_study=saved['source_study'],reading=checked,
                exact_numeric_token_adaptation=True,original_primary_rewritten=False,current_P8_coordinator_cleanup_execution_attested=False))
            need(record(path)=={k:saved['source_study'][k] for k in ('bytes','sha256')},'actual_study_unchanged')
        baseline=D/'NativeChecks/p8-traincal541-n14-span50-r01-seq-01';accepted547=D/'Reviews/p8-whole-span50-TrainCal547-reading-01'
        need(record(accepted547/'independent-whole-TrainCal-reading.json')==dict(bytes=3959,sha256='7ca20529cd59a77a9165462a72c7a530fa0a831762f284ae629f0f2cf0f82e81'),
            'actual_whole547_baseline')
        regression_dir=OUT/'managed50-regression';regression_dir.mkdir(exist_ok=False)
        original_root=read(baseline/'peer-transport542.json')['origin']+'\\native-gate\\native\\P8ScientificCalStore'
        baseline_reading=parent.read_parent(baseline/'native-gate/native/P8ScientificTrainCal',read(baseline/'inputs/runtime-case.json'),
            regression_dir,original_store_root=original_root)
        need(baseline_reading==read(accepted547/'independent-whole-TrainCal-reading.json'),'managed_whole_reading_exactly_unchanged_after_common_stream_extraction')
        with redirect_stdout(io.StringIO()):p5sealer.verify(args)
        need(len(results)==4 and len(withheld)==4 and len(faults)==28 and sum(v['reading']['windows'] for v in results)==512 and
            sum(v['reading']['batch_readings'] for v in results)==480 and source_closure(SDK)==before_sdk,'whole_declared_stream_scope_and_unchanged_SDK')
        need(sum(v.stat().st_size for v in OUT.rglob('*') if v.is_file())<=p['maximum_output_bytes'],'whole_derivative_cache_budget')
        save(OUT/'actual-stream-checks.json',dict(complete=True,positive_histories=results,withheld_journal_format_controls=withheld,
            negative_controls=faults,managed_regression=baseline_reading,actual_checks=37,
            original558_failure=ref(previous/'verification.json'),
            original559_failure=ref(failed559/'verification.json'),current_native_event_table_guard_remains_strict=True,
            current_P8_coordinator_cleanup_execution_attested=False,new_P8_local_Train_attested=False,full_P8_accepted=False))
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],actual_checks=37,
            actual_local_windows=512,actual_learning_batches=480,managed_regression_windows=19,actual_fault_controls=28,
            checks=ref(OUT/'actual-stream-checks.json'))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_whole_local_stream_qualification');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_local560_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=14400) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())

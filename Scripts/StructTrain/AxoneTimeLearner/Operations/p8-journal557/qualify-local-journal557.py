"""Qualify whole local phase/journal semantics on four retained P5 histories.

Metadata and final residuals only; no new model or dense/feedback attestation.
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
OWN=C/'p8-journal557-source-01'
OUT=D/'Reviews/p8-local-journal557-qualification-01'
JOB=C/'p8-journal557-job-01'
ACCEPTED=D/'Reviews/p8-local-feedback548-qualification-01'
SOURCE548='7288955e524f18eebb99948836e176a5f0365d7a'
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_journal557_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_journal557_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)



def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_journal557_source' and len(own['files'])==3,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_local_journal557_qualification',schema_version=1,node='AQUA3060',
        actual_source_attempt='p5-local-span50-full-0a8795fa-01',qualified_source548_root=SOURCE548,
        explicit_report_profile='legacy_P5_without_peer_transitions_v1',original556_failure_preserved=True,
        cases=4,maximum_windows_per_case=128,positive_histories=4,actual_fault_controls=40,total_checks=44,
        maximum_output_bytes=16*MIB,Native_allowed=False,models_allowed=False,compiler_allowed=False,
        new_claims_allowed=False,new_reservations_allowed=False,new_P8_local_Train_attested=False,
        dense_or_feedback_rereading_attested=False,whole_local_training_reader_attested=False,full_P8_accepted=False,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),'published_scope')
    sys.path.insert(0,str(SDK));sys.path.insert(0,str(OWN));return own,p


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,
        new_claims_created=False,new_reservations_created=False,new_P8_local_Train_attested=False,
        dense_or_feedback_rereading_attested=False,whole_local_training_reader_attested=False,full_P8_accepted=False)
    try:
        own,p=declaration()
        previous=D/'Reviews/p8-local-journal556-qualification-01';failed=read(previous/'verification.json');closed=read(previous/'owner.json')
        need(failed['complete'] is False and failed['finished'] is True and "KeyError: 'peer_transitions'" in failed['error'] and
            closed['all_processes_closed'] is True and closed['returncode']==1 and
            closed['process_times']['creation_filetime']=='134414308524310916' and
            closed['process_times']['exit_filetime']=='134414308673313723' and
            closed==read(C/'p8-journal556-job-01/result.json'),'preserved_specific_closed556_format_failure')
        need(record(ACCEPTED/'verification.json')==dict(bytes=951,sha256='f6cd27ffc623e1160d12987d24e18510df6b39a82a0f1ca0b6581d4c7b89e73b') and
            read(ACCEPTED/'verification.json')['complete'] is True and natural(read(ACCEPTED/'owner.json')),'accepted_actual548_source_qualification')
        entry=C/'p8-reading526-source-01/read-first-evaluation-window526.py'
        need(entry.read_bytes()==blob('921f02ef08c6aa6e7721d0f2a74792eb8f70839b',
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-reading526/read-first-evaluation-window526.py'),'qualified526_context')
        prefix=load('P8_journal557_qualified526',entry);prefix.reader_context()
        source_dir=C/'p8-feedback548-source-01'
        for name,scope in [('qualify-local-feedback548.py','Operations/p8-feedback548/qualify-local-feedback548.py'),
            ('Seal-Server15Attempt.py','Seal-Server15Attempt.py')]:
            need((source_dir/name).read_bytes()==blob(SOURCE548,'Scripts/StructTrain/AxoneTimeLearner/'+scope),'accepted548_exact_helpers')
        source=load('P8_journal557_source548',source_dir/'qualify-local-feedback548.py')
        sealer=load('P8_journal557_sealer548',source_dir/'Seal-Server15Attempt.py')
        module=load('P8_journal557_reader',OWN/'p8_local_journal_reading.py')
        from contextlib import redirect_stdout
        import io
        from types import SimpleNamespace
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
        from Scripts.StructTrain.AxoneTimeLearner.durable_arbor_store_reading import identity
        before_sdk=source_closure(SDK)
        args=SimpleNamespace(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',maximum_bytes=4*GIB,maximum_files=20000,
            verify_pointer=D/'Seals/p5-local-span50-full-0a8795fa-01/pointer.archive.json')
        with redirect_stdout(io.StringIO()):sealer.verify(args)
        accepted=read(ACCEPTED/'actual-feedback-checks.json');results=[];faults=[]
        for saved in accepted['positive_windows']:
            path=Path(saved['source_study']['path']);need(record(path)=={k:saved['source_study'][k] for k in ('bytes','sha256')},'same_original_study')
            study=read(path);folder=path.parent;rows={v['path']:v for v in study['artifacts']}
            condition=json.loads(source.payload(folder,rows['condition.json']));report=json.loads(source.payload(folder,rows['training.json.zlib']))
            declared=dict(learning_presentations=condition['learning_presentations'],maximum_presentations=condition['maximum_presentations'],
                source_isi_s=condition['source_isi_s'],teacher_first_isi_s=condition['teacher_first_isi_s'],rules=[condition['rule']]*4,
                plasticity_enabled=condition['plasticity_enabled'],feedback_mode=condition['method'],
                initial_delay_ticks=condition['initial_delay_ticks'],tolerances=condition['tolerances'])
            entries=[v for v in study['index'] if v['phase']=='Train'];captures=[]
            need(1<=len(entries)<=128,'bounded_all_actual_Train_metadata')
            for ordinal,index in enumerate(entries):
                need(index['id']=='train'+str(ordinal) and rows[index['evidence']['path']]==index['evidence'],'whole_ordered_actual_metadata_inventory')
                value=json.loads(source.payload(folder,index['evidence']));packet=value['evidence'];observation=packet['observation'];prepared=packet['prepared']
                revision=digest(value['identity'])
                need(identity(value['tree_model_identity'])==value['identity']['tree_sha256'] and
                    identity(value['receiver_model_identity'],4)==value['identity']['receiver_sha256'] and
                    prepared['base_model_revision']==prepared['effective_model_revision']==revision,'typed_capture_identity_components')
                captures.append(dict(purpose=value['purpose'],input=value['input_index'],
                    trial=(observation['specification']['run_id'],observation['specification']['trial_id']),
                    revision=revision,epoch=prepared['model_epoch'],valid=observation['valid'],
                    capture_complete=value['capture_complete'],packet_preserved=value['packet_preserved'],observation=observation,
                    before_ticks=value['delay_before_ticks'],after_ticks=value['delay_after_ticks']))
            paths=[dict(id='axon_p'+str(i)) for i in range(1,5)]
            kwargs=dict(captures=captures,paths=paths,declared=declared,pattern_hash=digest(condition['source_isi_s']),
                schema_profile=p['explicit_report_profile'])
            checked=module.audit_journal(report,**kwargs)
            try:module.audit_journal(report,**dict(kwargs,schema_profile='current_sequential_v1'))
            except ValueError as error:faults.append(dict(case_id=saved['case_id'],field='missing_required_current_peer_transitions',rejected=True,reason=str(error)))
            else:raise ValueError('P8_journal557_legacy_absence_accepted_as_current_report')
            for label in ('phase','omitted_journal_window','budget','completed_count','plasticity','terminal_revision',
                'reused_actual_trial','events_outside_plastic_phase','invented_certificate'):
                changed=copy.deepcopy(report);other=captures
                if label=='phase':changed['journal'][0]['purpose']='LocalPlasticity'
                elif label=='omitted_journal_window':changed['journal'].pop(0)
                elif label=='budget':changed['declared_learning_presentations']-=1
                elif label=='completed_count':changed['completed_observations']+=1
                elif label=='plasticity':changed['plasticity_enabled']=not changed['plasticity_enabled']
                elif label=='terminal_revision':changed['current_model_revision']='0'*64
                elif label=='reused_actual_trial':other=copy.deepcopy(captures);other[1]['trial']=other[0]['trial']
                elif label=='events_outside_plastic_phase':changed['journal'][0]['local_events']=[dict(invented=True)]
                elif 'final_certificate' in changed:changed['final_certificate']['residuals'][0]['target_raw_potential']+=1.
                else:changed['final_certificate']=dict(exact=True)
                try:module.audit_journal(changed,**dict(kwargs,captures=other))
                except ValueError as error:faults.append(dict(case_id=saved['case_id'],field=label,rejected=True,reason=str(error)))
                else:raise ValueError('P8_journal557_actual_fault_accepted_'+label)
            results.append(dict(case_id=saved['case_id'],source_study=saved['source_study'],source_training=rows['training.json.zlib'],
                reading=checked,full_metadata_identity_components_checked=True,dense_or_feedback_rereading_attested=False))
            need(record(path)=={k:saved['source_study'][k] for k in ('bytes','sha256')},'original_study_unchanged')
        with redirect_stdout(io.StringIO()):sealer.verify(args)
        need(len(results)==4 and len(faults)==40 and source_closure(SDK)==before_sdk,'four_histories_forty_faults_unchanged_primary_and_SDK')
        need(sum(v.stat().st_size for v in OUT.rglob('*') if v.is_file())<=p['maximum_output_bytes'],'bounded_derivatives')
        save(OUT/'actual-journal-checks.json',dict(complete=True,positive_histories=results,negative_controls=faults,actual_checks=44,
            original548_proof=ref(ACCEPTED/'verification.json'),original556_failure=ref(previous/'verification.json'),
            explicit_report_profile=p['explicit_report_profile'],current_report_guard_remains_strict=True,
            whole_local_training_reader_attested=False,new_P8_local_Train_attested=False))
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],actual_checks=44,
            positive_histories=4,actual_fault_controls=40,actual_Train_metadata_windows=sum(v['reading']['windows'] for v in results),
            phase_journal_and_terminal_residuals_qualified=True,checks=ref(OUT/'actual-journal-checks.json'))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_retained_phase_journal_qualification');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_journal557_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())

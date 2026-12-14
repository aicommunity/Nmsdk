"""Independently audit closed peer P1 captures and every physical CSV sample."""
from __future__ import annotations
import argparse
import contextlib
import importlib.util
import io
import json
import os
import re
from pathlib import Path,PureWindowsPath
import socket
import subprocess
import sys
import traceback
import xml.etree.ElementTree as ET

SDK=Path(r'C:\Projects\nmsdk-axone-sdks\2afbe214')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def relocated_bundle(native,original_directory,verify_bundle,read,need,record):
    """Check retained peer paths as provenance; never rewrite them to .15."""
    bundle=native/'external-inputs.bundle.json';packed=bundle.read_bytes();actual=record(bundle)
    proof=verify_bundle(bundle,verify_originals=False)
    need(read(native/'input-bundle-before.json')==read(native/'input-bundle-after.json')==
        dict(proof,original_sources_rechecked=True),'node_p1_reader_original_bundle_checks_changed')
    original=str(original_directory/'external-inputs.bundle.json')
    declaration=dict(name='exact_input_bundle',path=original,bytes=len(packed),sha256=actual['sha256'])
    need(read(native/'gate-specification.json')['data_inputs']==[declaration],'node_p1_reader_original_bundle_declaration_changed')
    before=read(native/'native-gate/data-inputs-before.json');after=read(native/'native-gate/data-inputs-after.json')
    for captured in (before,after):
        roles=captured['descriptor']['roles']
        need(captured['source_bytes_unchanged'] is True and captured['staged_bytes_unchanged'] is True and
            captured['native_execution_attested'] is False and set(roles)=={'input0'},'node_p1_reader_original_input_capture')
        role=roles['input0']
        need(role['source_path']==original and role['staged_name']=='exact_input_bundle' and
            role['bytes']==len(packed) and role['sha256']==actual['sha256'],
            'node_p1_reader_original_input_role_changed')
    need(before['descriptor']==after['descriptor'] and
        (native/'native-gate/native-inputs/exact_input_bundle').read_bytes()==packed,
        'node_p1_reader_original_staged_bundle_changed')
    return dict(proof,original_source_path=original,consolidated_bundle=str(bundle),
        original_paths_rewritten=False,original_before_after_descriptor_equal=True,staged_copy_equal=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--group-id',required=True)
    p.add_argument('--analysis-producer-root',help='Explicit auxiliary reader root; native producer remains unchanged')
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if os.name!='nt' or socket.gethostname().upper()!='AQUA3060':raise RuntimeError('node_p1_reader_server15')
    sys.dont_write_bytecode=True;own=Path(__file__).parent
    os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','')
    if not re.fullmatch('p1-node-b[0-9]{3}',a.group_id):raise RuntimeError('node_p1_reader_group_id')
    preliminary=json.loads((DATA/'Dispatch/P1/node-envelope-v1'/a.group_id/'group.json').read_bytes())
    native_own=DATA/'Experiments'/('p1-node-2afbe214-'+a.group_id+'-01')/'producer'
    # Validate captured native actor bytes before importing them. An auxiliary
    # reader never claims to be the original (already closed) native actor.
    for r in preliminary['producer_records']:
        raw=(native_own/Path(r['workspace_path']).name).read_bytes().replace(b'\r\n',b'\n')
        expected=subprocess.check_output([str(GIT),'-C',r'C:\Projects\nmsdk-axone-timelearner','show',
            preliminary['producer_root_commit']+':'+r['workspace_path']],creationflags=0x08000000)
        if raw!=expected:raise RuntimeError('node_p1_reader_captured_actor_not_published')
    analysis_root=a.analysis_producer_root or preliminary['producer_root_commit']
    if not re.fullmatch('[0-9a-f]{40}',analysis_root):raise RuntimeError('node_p1_reader_exact_analysis_root')
    for name in (Path(__file__).name,'Seal-Server15Attempt.py'):
        expected=subprocess.check_output([str(GIT),'-C',r'C:\Projects\nmsdk-axone-timelearner','show',
            analysis_root+':Scripts/StructTrain/AxoneTimeLearner/'+name],creationflags=0x08000000)
        if (own/name).read_bytes().replace(b'\r\n',b'\n')!=expected:raise RuntimeError('node_p1_reader_analysis_actor_not_published')
    sys.path[:0]=[str(native_own),str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
    import node_conduction_execution as x
    from Scripts.StructTrain.AxoneTimeLearner import conduction_primary_claim as claims
    from Scripts.StructTrain.AxoneTimeLearner import conduction_envelope_audit as audit
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    from Scripts.StructTrain.AxoneTimeLearner.native_input_bundle import verify as verify_bundle
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    c=x.common;seal=load('node_p1_reader_seal',own/'Seal-Server15Attempt.py');seal.root_identity(DATA,x.ARCHIVE)
    out=a.output.resolve();x.need(not out.exists() and out.is_relative_to(DATA/'Experiments'),'node_p1_reader_fresh_output');out.mkdir()
    report=dict(kind='axone_node_conduction_analysis',schema_version=1,analysis_complete=False,finished=False,
        models_executed_by_reader=False,learning_performed=False,classification_evaluated=False,rows=[],failed_cases=[],
        producer_sha256=x.record(__file__)['sha256'],analysis_producer_root=analysis_root,
        original_native_producer_root=preliminary['producer_root_commit'],original_native_producer_changed=False)
    pool=DiskCapacity(r'C:\Projects\nmsdk-axone-control\node-conduction-primary-capacity-v1')
    def sealed(folder,role):
        pointer=DATA/'Seals'/folder.name/'pointer.archive.json'
        with contextlib.redirect_stdout(io.StringIO()):
            if not pointer.exists():seal.seal(argparse.Namespace(data_root=DATA,archive_id=x.ARCHIVE,attempt=folder,role=role,
                seal_id=folder.name,maximum_bytes=4*x.binding.GIB,maximum_files=30000))
            seal.verify(argparse.Namespace(data_root=DATA,archive_id=x.ARCHIVE,verify_pointer=pointer,
                maximum_bytes=4*x.binding.GIB,maximum_files=30000))
        return pointer,x.read(pointer)
    try:
        group=x.read(DATA/'Dispatch/P1/node-envelope-v1'/a.group_id/'group.json');x.validate_group_schema(group)
        folder=DATA/'Experiments'/x.group_label(group);execution=x.read(folder/'result.json')
        x.need(execution['kind']=='axone_node_conduction_group_execution' and execution['execution_profile']==x.SCOPE and
            execution['compiled_root_commit']==x.ROOT and execution['producer_root_commit']==group['producer_root_commit'] and
            execution['all_owned_worker_jobs_closed'] is True and execution['archive_drive']['released'] is True and
            execution['dispatch_document']==group and PureWindowsPath(execution['local_staging_root'])==PureWindowsPath(x.local(group)),
            'node_p1_reader_closed_group_required')
        for r in group['producer_records']:
            raw=(folder/'producer'/Path(r['workspace_path']).name).read_bytes().replace(b'\r\n',b'\n')
            published=subprocess.check_output([str(GIT),'-C',r'C:\Projects\nmsdk-axone-timelearner','show',
                group['producer_root_commit']+':'+r['workspace_path']],creationflags=0x08000000)
            x.need(raw==published and __import__('hashlib').sha256(raw).hexdigest()==r['canonical_lf_sha256'],
                'node_p1_reader_producer_not_published')
        registry=folder/'registry';cap=x.read(registry/'capability.json');run=execution['group_result'];gid=execution['group_id']
        x.need(c.files(registry)==execution['registry_capture']['files'],'node_p1_reader_registry_capture_changed')
        directory=registry/'groups'/gid;manifest=x.read(directory/'manifest.json');state=x.read(directory/'state.json')
        ledger=x.read(registry/'ledger.json');count=len(group['slots'])
        x.need(state['state']=='closed' and state['closure']['mode']=='owned_jobs_closed' and
            len(state['closure']['jobs'])==count and all(v['pids']==[] for v in state['closure']['jobs']) and
            len(ledger['allocations'])==1 and ledger['allocations'][0]['state']=='closed' and
            ledger['allocations'][0]['group_id']==gid and run['all_owned_worker_jobs_closed'] is True,
            'node_p1_reader_actual_job_closure')
        x.need(ledger['allocations'][0]['actual_output_bytes']==sum(r['bytes'] for r in c.files(directory).values()),
            'node_p1_reader_registry_byte_debit')
        group_pointer,_=sealed(folder,'analysis');closure=source_closure(SDK)
        x.need(closure['root']['head']==x.ROOT,'node_p1_reader_frozen_sdk')
        protocol=x.read(SDK/x.PROTOCOL)
        # The old Aqua-bound contract contains historical Python supervisor
        # hashes. Register actual, unchanged SDK2af bytes against its Git objects,
        # while separately retaining the original five-test C++/library proof.
        from Scripts.StructTrain.AxoneTimeLearner import conduction_runtime
        _,trees=conduction_runtime.admission(SDK,x.ROOT,DATA,
            DATA/'Seals/p1-envelope-admission-5c2f63ac-01/pointer.archive.json',seal)
        batches={};actual_records=[];historical_differences=[]
        for r in protocol['source_records']:
            name=r['workspace_path'];module='root';relative=name
            for candidate in sorted((m for m in closure if m!='root'),key=len,reverse=True):
                if name.startswith(candidate+'/'):module=candidate;relative=name[len(candidate)+1:];break
            batches.setdefault(module,[]).append((r,relative))
        for module,items in batches.items():
            repo=SDK if module=='root' else SDK/module;commit=closure[module]['head']
            request=''.join(commit+':'+relative+'\n' for _,relative in items).encode()
            packed=subprocess.check_output([str(GIT),'-C',str(repo),'cat-file','--batch'],input=request,creationflags=0x08000000)
            position=0
            for old,relative in items:
                end=packed.index(b'\n',position);header=packed[position:end].split();x.need(len(header)==3 and header[1]==b'blob','node_p1_reader_git_blob_missing')
                size=int(header[2]);expected=packed[end+1:end+1+size].replace(b'\r\n',b'\n');position=end+size+2
                raw=(SDK/old['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
                x.need(raw==expected,'node_p1_reader_actual_published_sdk_dependency_changed:'+old['workspace_path'])
                actual=dict(workspace_path=old['workspace_path'],canonical_lf_bytes=len(raw),
                    canonical_lf_sha256=__import__('hashlib').sha256(raw).hexdigest(),git_module=module,git_commit=commit)
                actual_records.append(actual)
                if len(raw)!=old['canonical_lf_bytes'] or actual['canonical_lf_sha256']!=old['canonical_lf_sha256']:
                    historical_differences.append(dict(historical=old,actual=actual))
            x.need(position==len(packed),'node_p1_reader_git_batch_trailing_data')
        report['actual_sdk_dependency_registration']=actual_records
        report['historical_bound_protocol_record_differences']=historical_differences
        report['original_cpp_metadata_and_library_proof_rechecked']=True
        report['production_library_trees']=trees
        limits_helper=load('node_p1_reader_limits',native_own/'Finalize-Server15NodeGroupControls.py')
        physics=load('node_p1_reader_physics',SDK/(x.SCRIPTS+'Analyze-Server15RecoveryFollowup.py'))
        helper=load('node_p1_reader_trace',SDK/(x.SCRIPTS+'Analyze-Server15Conduction.py'))
        events=load('node_p1_reader_events',SDK/(x.SCRIPTS+'Analyze-Server15Factory.py'))
        parent=load('node_p1_reader_reference',SDK/(x.SCRIPTS+'Analyze-Server15ConductionEnvelope.py'))
        intervals={};native_jobs=set()
        for i,row in enumerate(group['slots']):
            case=row['case_id'];attempt=row['attempt_id'];native=DATA/'NativeChecks'/attempt
            try:
                x.need(c.files(native)==execution['native_copies'][case]['files'],'node_p1_reader_native_copy_changed')
                pointer,np=sealed(native,'native');status=np['status']
                ticket_path=DATA/'Reservations/MainDisk'/(attempt+'.json');ticket=x.read(ticket_path)
                with pool.transaction() as db:allocation=db.execute('SELECT state,closure_record FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
                if allocation['state']=='reserved':pool.commit_closed(ticket['token'],np['total_bytes'],np)
                else:x.need(allocation['state']=='committed' and json.loads(allocation['closure_record'])==np,'node_p1_reader_quantity_changed')
                x.need(status['native_checks_passed'] is True and status['process_closure']=='bound_windows_job_closed' and
                    status['validity']=='valid','node_p1_reader_native_capture_invalid')
                config,body=x.scientific_binding(DATA,x.reference(DATA,row['scientific_binding']),group=group,case_id=case,attempt_id=attempt)
                primary=config['primary_identity'];claim=claims.existing(Path(config['permanent_claim_directory']),config['source_condition'],
                    primary['production_library_trees'],primary['producer_cpp_sha256'],x.ROOT,attempt)
                x.need(x.record(claim)==body['central_claim_authority']['record'],'node_p1_reader_actual_central_claim_changed')
                nv=x.read(native/'result.json');runtime=x.read(native/'runtime.json');process=x.read(native/'native-gate/process/result.json')
                owned=x.read(native/'native-gate/process/owned-process.json')
                x.need(nv['selected_test_id']==config['selected_test_id'] and nv['native_checks_passed'] is True and
                    runtime['source_closure']==closure and runtime['execution_profile']==x.SCOPE and
                    x.read(native/'runtime-files-before.json')==x.read(native/'runtime-files-after.json') and
                    x.read(native/'runtime-files-before.json')==x.read(folder/'runtime-copies.json')[case]['inventory'] and
                    process['execution']=='completed' and process['returncode']==0 and process['all_processes_closed'] is True and
                    process['cooperative_capture']=='completed' and process['runtime_provenance']=='loaded_files_captured' and
                    not process['descendants_terminated'],'node_p1_reader_runtime_or_native_closure')
                registration=x.read(directory/('registration-'+str(i)+'.json'));binding=registration['binding'];worker=manifest['workers'][i]
                before=x.read(native/'native-group-admission-before.json');after=x.read(native/'native-group-admission-after.json')
                x.need(before==after and before['execution_scope']==x.SCOPE and before['scientific_execution_authorized'] is True and
                    before['group_id']==gid and before['case_id']==case and before['worker_binding']==binding and
                    before['owner']==manifest['owner'] and before['caller_pid']==binding['pid'] and
                    before['caller_kernel_job_membership_verified'] is True and before['coordinator_lock_observed_held'] is True,
                    'node_p1_reader_actual_scientific_admission')
                for r in before['external_data_inputs']:
                    copied=native/'admission-inputs'/(r['name']+'.json')
                    relative=PureWindowsPath(r['path']).relative_to(PureWindowsPath(cap['directory']))
                    x.need(c.record(copied)=={k:r[k] for k in ('bytes','sha256')} and
                        c.record(registry/relative.as_posix())==c.record(copied),'node_p1_reader_captured_live_binding_changed')
                x.need(limits_helper.applied_limits_unchanged(x.read(native/'native-gate/process/limits-before-exec.json'),
                    x.read(native/'native-gate/process/limits-after.json'),x.LIMITS['native_memory_bytes']) and
                    limits_helper.applied_limits_unchanged(x.read(directory/('w'+str(i))/'limits-before-exec.json'),
                    x.read(directory/('w'+str(i))/'limits-after.json'),x.LIMITS['worker_memory_bytes']),
                    'node_p1_reader_applied_limits_changed')
                outer=run['workers'][case];start,end=(int(process['process_times'][k]) for k in ('creation_filetime','exit_filetime'))
                x.need(owned['creation_filetime']==process['process_times']['creation_filetime'] and outer['job_name']==worker['job_name'] and
                    outer['all_processes_closed'] is True and outer['execution']=='completed' and outer['returncode']==0 and
                    not outer['descendants_terminated'] and outer['process_times']['creation_filetime']==binding['creation_filetime'] and
                    int(outer['process_times']['creation_filetime'])<=start<end<=int(outer['process_times']['exit_filetime']),
                    'node_p1_reader_nested_kernel_intervals')
                tests=list(ET.parse(native/'native-gate/native.xml').iter('testcase'))
                x.need(len(tests)==1 and tests[0].get('classname')+'.'+tests[0].get('name')==config['selected_test_id'] and
                    tests[0].get('status')=='run' and tests[0].get('result')=='completed' and not list(tests[0].iter('failure')) and
                    not list(tests[0].iter('skipped')),'node_p1_reader_exact_test')
                bundle_check=relocated_bundle(native,PureWindowsPath(execution['local_staging_root'])/'NativeChecks'/attempt,
                    verify_bundle,x.read,x.need,x.record)
                original=config['source_condition'];profile_path=SDK/original['profile_input_record']['workspace_path']
                profile_input=x.read(profile_path);model,ref=parent.reference(DATA,seal,profile_input,canonical)
                artifacts=native/'native-gate/native/AxoneBurstDiagnostic'
                x.need({p.name for p in artifacts.iterdir()}=={case+'.json',case+'.csv'},'node_p1_reader_exact_artifacts')
                mp=artifacts/(case+'.json');metadata=x.read(mp)
                if original['carrier']=='NAxoneDelay':
                    x.need(not any(k.startswith('followup_') for k in metadata),
                        'node_p1_reader_ideal_fifo_must_not_claim_lt_profile')
                else:
                    x.need(metadata['followup_profile_input_sha256']==x.record(profile_path)['sha256'] and
                        metadata['followup_capacity_f']==profile_input['selected_profile']['capacity_f'] and
                        metadata['followup_lt_time_constant_s']==profile_input['selected_profile']['lt_time_constant_s'],
                        'node_p1_reader_effective_regenerative_profile')
                x.need(metadata['operating_envelope']==dict(family=original['family'],cold_repeat_group=original['cold_repeat_group'],
                    cold_repeat_index=original['cold_repeat_index'],declared_delay_s=original['delay_s'],independent_random_trial=False,
                    physiological_distance_assigned=False),'node_p1_reader_effective_source_and_repeat_metadata')
                result=audit.diagnostic(original,metadata,mp.with_suffix('.csv'),helper,events,canonical,
                    profile_input['selected_profile'],model,physics.node_physics)
                result.update(cold_repeat_group=original['cold_repeat_group'],cold_repeat_index=original['cold_repeat_index'],
                    family=original['family'],execution_node=group['execution_node'],native_pointer=str(pointer),
                    native_manifest_sha256=np['manifest']['sha256'],csv_sha256=x.record(mp.with_suffix('.csv'))['sha256'],
                    input_bundle_verification=bundle_check)
                report['rows'].append(result);intervals[case]=[start,end];native_jobs.add(process['job_name'])
            except Exception:report['failed_cases'].append(dict(case_id=case,attempt_id=attempt,error=traceback.format_exc()))
        x.need(source_closure(SDK)==closure,'node_p1_reader_sdk_changed_after_read')
        report.update(group_pointer=str(group_pointer),group_id=a.group_id,compiled_root_commit=x.ROOT,
            native_producer_root_commit=group['producer_root_commit'],native_kernel_intervals=intervals,
            distinct_native_jobs=len(native_jobs),accepted_conditions=len(report['rows']),declared_conditions=count,
            source_inputs_and_full_waves_checked=True,original_claims_retained=True,
            analysis_complete=len(report['rows'])==count and not report['failed_cases'])
    except Exception:report['error']=traceback.format_exc()
    report['finished']=True;x.write(out/'result.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('rows','native_kernel_intervals')}))
    return 0 if report['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())

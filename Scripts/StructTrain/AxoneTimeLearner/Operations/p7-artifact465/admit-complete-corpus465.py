"""Read retained complete-corpus codegen; never replay compiler or EXE.

The original macro-build owner remains negative. A separate bounded reader
checks its precise failure, all carried inputs and both corpus namespaces,
then creates a distinct runtime manifest for the genuinely new macro EXE.
"""
import ast
import copy
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
from types import FunctionType
import unittest

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\4683d09e')
CACHE=C.parent/'nmsdk-axone-timelearner'
OWN=C/'p7-artifact465-source-01'
OUT=D/'Reviews/p7-artifact465-01'
JOB=C/'p7-artifact465-job-01'
BUILD=D/'Reviews/p7-complete-corpus-macro463-build-02'
BUILDER=C/'build-complete-corpus463-02.py'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
HELPER=dict(pid=12736,creation_filetime='134413345465871750',
    executable=r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\vctip.exe')
CONSOLE=dict(pid=15824,creation_filetime='134413345244040153',executable=r'C:\Windows\System32\conhost.exe')
BUILD_FT='134413345243977412'
BUILD_JOB=r'Local\AxoneWorker-ea644951-54c4-4956-a8c3-4fc6ebfa17f1'
MIB=1024**2


def need(condition,reason):
    if not condition:raise ValueError('P7_complete_artifact_'+reason)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and
        job['returncode']==0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False)


def origin(docs):
    owner,proof,identity,timeout,lifecycle,checkpoint,inventory,compiled,linked,listed=docs
    need(owner['execution']=='descendants_remaining' and owner['validity']=='valid' and
        type(owner['returncode']) is int and owner['returncode']==1 and owner['all_processes_closed'] is True and
        owner['descendants_terminated'] is True and owner['job_name']==BUILD_JOB and
        owner['process_times']['creation_filetime']==BUILD_FT and
        owner['process_times']['exit_filetime']=='134413346278622832' and
        owner['descendants_at_main_exit']==owner['job_pids_after_main_signal']==[HELPER['pid']], 'exact_negative_owner')
    need(identity['pid']==17072 and identity['creation_filetime']==BUILD_FT and identity['job_name']==BUILD_JOB,
        'build_worker_identity')
    need(proof['complete'] is False and proof['finished'] is True and proof['compiler_executed'] is True and
        proof['models_executed'] is False and proof['test_bodies_executed'] is False and
        proof['scientific_P7_admitted'] is False and proof['successful_codegen_must_not_be_repeated'] is True and
        proof['error'].rstrip().endswith('RuntimeError: compiler_nonconsole_auxiliary_natural_exit_wait_expired'),
        'unpromoted_failed_origin')
    need(timeout['kind']=='axone_compiler_auxiliary_wait_expired' and timeout['worker_pid']==17072 and
        timeout['observed_nonconsole_auxiliary_identities']==timeout['last_nonconsole_auxiliaries']==[HELPER] and
        timeout['console_hosts_deferred_to_enclosing_owned_worker']==[CONSOLE] and
        timeout['identity_query_errors']==[] and timeout['identities_captured_from_retained_process_handles'] is True and
        timeout['processes_terminated_by_this_helper'] is False,'exact_vctip_only')
    need(lifecycle['kind']=='axone_compiler_auxiliary_lifecycle' and lifecycle['operation_completed'] is True and
        lifecycle['processes_terminated_by_this_scope'] is False and lifecycle['entire_job_closure_still_required'] is True and
        'operation_error' not in lifecycle and lifecycle['observation_error']==dict(type='RuntimeError',
        message='compiler_nonconsole_auxiliary_natural_exit_wait_expired'),'completed_operation')
    need(all(type(row['returncode']) is int and row['returncode']==0 for row in (compiled,linked,listed)),
        'compile_link_listing_zero')
    need(checkpoint['kind']=='axone_P7_complete_corpus_macro_codegen_checkpoint' and checkpoint['schema_version']==1 and
        all(type(checkpoint[key]) is int and checkpoint[key]==0 for key in ('compile_returncode','link_returncode','listing_returncode')) and
        checkpoint['listed_cases']==16751 and checkpoint['carried_objects']==88 and
        checkpoint['models_executed'] is False and checkpoint['scientific_P7_admitted'] is False and
        checkpoint['auxiliary_closure_still_required'] is True,'retained_codegen_checkpoint')
    need(inventory['complete'] is True and inventory['total_cases']==16751 and inventory['scientific_cases']==16740 and
        inventory['control_cases']==11 and inventory['test_bodies_executed'] is False,'full_listing')
    return dict(original_build_owner_complete=False,original_build_natural_closure=False,
        original_build_execution=owner['execution'],original_forced_helper=copy.deepcopy(HELPER),
        compiler_returncode=0,linker_returncode=0,listing_returncode=0,listed_scientific_conditions=16740,
        codegen_reused_without_recompilation=True,scientific_P7_admitted=False)


def qualification(docs):
    """New exact-origin controls; no old source suites or Native are repeated."""
    class OriginTests(unittest.TestCase):
        def test_actual_retained_origin(self):self.assertFalse(origin(docs)['original_build_natural_closure'])
        def reject(self,change):
            value=copy.deepcopy(docs);change(value)
            with self.assertRaises((ValueError,KeyError)):origin(value)
        def test_owner_promotion(self):self.reject(lambda d:d[0].update(execution='completed',returncode=0))
        def test_unknown_forced_descendant(self):self.reject(lambda d:d[0].update(descendants_at_main_exit=[999]))
        def test_helper_identity(self):self.reject(lambda d:d[3]['last_nonconsole_auxiliaries'][0].update(creation_filetime='1'))
        def test_incomplete_operation(self):self.reject(lambda d:d[4].update(operation_completed=False))
        def test_compile_failure(self):self.reject(lambda d:d[7].update(returncode=1))
        def test_partial_listing(self):self.reject(lambda d:d[6].update(total_cases=16750))
        def test_missing_checkpoint(self):self.reject(lambda d:d[5].update(auxiliary_closure_still_required=False))
    with (OUT/'new-origin-tests.log').open('x',encoding='utf-8') as stream:
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(OriginTests))
    counts=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
    need(counts==dict(tests_run=8,failures=0,errors=0,skipped=0),'new_origin_tests');return counts


def legacy_audit(builder,policy):
    """Run every accepted old physical check with its three sinks read-only."""
    record,read=builder.record,builder.read
    for ref in policy['legacy_completion'].values():need(record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')},'legacy_completion_bytes')
    accepted=read(policy['legacy_completion']['proof']['path']);owner=read(policy['legacy_completion']['owner']['path'])
    need(accepted['complete'] is True and owner['complete'] is True and natural(owner['owned_job']) and
        owner['verification']==policy['legacy_completion']['proof'],'closed_legacy_artifact')
    completion=load('artifact465_accepted_completion',C/'finish-retained-codegen451.py')
    unused,prior_policy=completion.declaration();prior=prior_policy['original451']
    original=load('artifact465_original_physical_audit',prior['controller']['path'])
    old_own,old_policy=original.declaration();namespace=dict(original.__dict__)
    for name,value in list(namespace.items()):
        if isinstance(value,FunctionType) and value.__globals__ is original.__dict__:
            namespace[name]=FunctionType(value.__code__,namespace,name,value.__defaults__,value.__closure__)
    expected={str(Path(prior[key]['path'])):prior[key] for key in ('runtime','context','origin')};saves=[]
    def unchanged_save(path,value):
        path=str(Path(path));need(path in expected and completion.bound(expected[path])==value,'legacy_immutable_sink');saves.append(path)
    namespace['save']=unchanged_save
    tree=ast.parse(Path(original.__file__).read_bytes());audit=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='audit')
    changes=0
    for node in ast.walk(audit.body[-1]):
        if isinstance(node,ast.Subscript) and isinstance(node.value,ast.Name) and node.value.id=='policy' and \
            isinstance(node.slice,ast.Constant) and node.slice.value=='build_worker_identity':
            node.slice.value='worker_identity';changes+=1
    need(changes==1 and isinstance(audit.body[-1],ast.Return),'qualified_legacy_return_key')
    exec(compile(ast.fix_missing_locations(ast.Module(body=[audit],type_ignores=[])),original.__file__,'exec'),namespace)
    result=namespace['audit'](old_own,old_policy)
    need(result['complete'] is True and len(saves)==3 and sorted(saves)==sorted(expected) and
        result['runtime_manifest']==prior['runtime'] and
        result['runtime_fingerprint']==accepted['runtime_fingerprint'],'full_legacy_readback')
    return read(prior['runtime']['path']),dict(legacy_proof=policy['legacy_completion']['proof'],
        physical_audit_reexecuted=True,old_saves_checked_without_rewriting=3,
        old_source_tests_repeated=False,full35602_configs_and310_parents_rechecked=True)


def declaration(builder):
    own=builder.read(OWN/'source.json');policy=builder.read(OWN/'protocol.json')
    need(own['kind']=='axone_P7_complete_corpus_artifact_source' and len(own['files'])==1,'source_schema')
    row=own['files'][0]
    need(builder.record(__file__)=={k:row[k] for k in ('bytes','sha256')} and
        Path(__file__).read_bytes()==(OWN/row['name']).read_bytes()==
        builder.git_blob(CACHE,own['root_commit'],row['workspace_path']),'actual_source_git_bytes')
    pair=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==builder.git_blob(CACHE/'Bin',own['bin_commit'],own['policy_workspace_path']) and
        policy['kind']=='axone_P7_complete_corpus_artifact_protocol' and policy['schema_version']==1 and
        policy['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=7200) and
        all(policy[key] is False for key in ('compiler_allowed','executable_invocation_allowed','models_allowed','native_execution_allowed')),
        'published_policy')
    packet=builder.read(OWN/'source-packet-verification.json')
    need(packet['complete'] is True and all(r['all_selected_objects_present'] and not r['alternates_or_remotes_used'] for r in packet['checks']),
        'isolated_source_packet')
    return own,policy


def worker():
    state=dict(complete=False,finished=False,compiler_executed=False,executable_invoked=False,models_executed=False,
        old_source_suites_repeated=False,native_execution_allowed=False,scientific_P7_admitted=False)
    try:
        need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
        os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
        builder=load('artifact465_original_macro_builder',BUILDER)
        own,policy=declaration(builder);builder.binding()
        macro_source=builder.read(builder.OWN/'source.json')
        need(macro_source['root_commit']=='dc48b0ae06522b158ff677d102319c88283031f7' and
            macro_source['bin_commit']=='cbcdab40af82035b7cff2c0397ab7861f7b40768','exact_new_macro_source_pair')
        record,read,save=builder.record,builder.read,builder.save
        refs=policy['macro_records']
        def bound(ref,maximum=MIB):
            need(record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')},'bound_record');return read(ref['path'],maximum)
        docs=[bound(refs[name]) for name in ('owner.json','verification.json')]
        identity_path=C/'p7-complete-macro463-job-02/owned-process.json'
        docs.append(read(identity_path))
        docs.extend(bound(refs[name]) for name in ('compiler-auxiliary-timeout.json','compiler-auxiliary-lifecycle.json',
            'codegen-checkpoint.json','linked-inventory.json','compile-result.json','link-result.json','listing-result.json'))
        state['new_source_tests']=qualification(docs);negative=origin(docs)
        old_runtime,legacy=legacy_audit(builder,policy);state['legacy_physical_audit']=legacy
        helper,unused,helpers=builder.qualified_helpers();contract,rows=builder.complete_inputs();builder.check_namespace(rows)
        plan=read(BUILD/'build-plan.json');old_plan=read(builder.ORIGINAL/'build-plan.json');inputs=bound(refs['input-records.json'])
        expected=builder.commands(old_plan)
        response=helper.argv((builder.ORIGINAL/'link-inputs.rsp').read_text(encoding='utf-8').rstrip('\r\n'))
        need(response[:len(old_plan['object_inputs'])]==old_plan['object_inputs'],'old_actual_link_response')
        expected['library_arguments']=response[len(old_plan['object_inputs']):]
        checkpoint=docs[5];need(plan==expected==checkpoint['argument_projection'],'exact_four_compile_five_link_changes')
        import full_bound_p7_repaired_artifacts as artifacts
        artifacts.check_compiler_response(plan['compile_arguments'],(BUILD/'compile.rsp').read_text(encoding='utf-8'))
        need(record(BUILD/'compile.rsp')==docs[7]['response'] and
            helper.argv((BUILD/'link-inputs.rsp').read_text(encoding='utf-8').rstrip('\r\n'))==plan['object_inputs']+plan['library_arguments'],
            'actual_compile_link_response')
        for path,ref in {**inputs['carried_inputs'],**inputs['tools']}.items():need(record(path)==ref,'unchanged_carried_inputs_and_tools')
        for path in plan['object_inputs']:
            need((path==plan['new_object'] and record(path)=={k:checkpoint['object'][k] for k in ('bytes','sha256')}) or
                (path in inputs['carried_inputs'] and record(path)==inputs['carried_inputs'][path]),'all89_object_inputs')
        need(plan['carried_objects']==88 and plan['new_translation_units']==1 and
            record(checkpoint['executable']['path'])=={k:checkpoint['executable'][k] for k in ('bytes','sha256')} and
            record(checkpoint['object']['path'])=={k:checkpoint['object'][k] for k in ('bytes','sha256')},'retained_object_executable')
        from Scripts.StructTrain.TimeLearner.gtest_full_names import parse_listing
        names=parse_listing((BUILD/'linked-tests.stdout.log').read_text(encoding='utf-8'))
        old_names=parse_listing((builder.ORIGINAL/'linked-tests.stdout.log').read_text(encoding='utf-8'))
        import hashlib
        inventory_digest=hashlib.sha256((json.dumps(sorted(names),separators=(',',':'))+'\n').encode()).hexdigest()
        need(len(names)==16751 and set(names)==set(old_names) and docs[6]['exact_inventory_sha256']==inventory_digest,
            'physical_full_listing_without_invocation')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from runtime_backend_binding import check_windows_backend
        need(source_closure(builder.BASESDK)==read(BUILD/'source-before.json')==read(builder.ORIGINAL/'base-source-before.json') and
            source_closure(SDK)==old_runtime['source_closure'],'unchanged_six_libraries_and_execution_sdk')
        runtime=BUILD/'runtime';old_directory=builder.ORIGINAL/'runtime'
        roster={p.relative_to(runtime).as_posix():record(p) for p in runtime.rglob('*') if p.is_file()}
        old_roster={p.relative_to(old_directory).as_posix():record(p) for p in old_directory.rglob('*') if p.is_file()}
        need(set(roster)==set(old_roster) and len(roster)==20 and all(roster[n]==old_roster[n] for n in roster if n!=builder.EXE),
            'exact_runtime_assets_with_only_new_exe')
        for path,ref in checkpoint['deployed_assets'].items():need(record(path)==ref and roster[Path(path).relative_to(old_directory).as_posix()]==ref,
            'declared_runtime_asset')
        manifest=copy.deepcopy(old_runtime)
        manifest['executable']=file_record(runtime/builder.EXE);manifest['app_ini']=file_record(runtime/'NeuroModelerConsole.ini')
        manifest['resolved_libraries']=[file_record(runtime/Path(row['path']).relative_to(old_directory)) for row in old_runtime['resolved_libraries']]
        manifest['runtime_auxiliary_files']={'qt.conf':file_record(runtime/'qt.conf')}
        manifest['loader_environment']['PATH']=str(runtime)+';'+str(GIT.parent)+r';C:\Windows\System32'
        manifest['build_flags'].update(role='axon_full_bound_p7_complete_cpp_corpus',
            build_origin='retained_complete_macro_after_vctip_wait_failure',common_corpus_directory=str(builder.NEW_CORPUS),
            source_corpus_inventory_sha256=contract['complete_inventory']['sha256'],linked_inventory_sha256=refs['linked-inventory.json']['sha256'],
            closed_build_owner_sha256=refs['owner.json']['sha256'],closed_build_proof_sha256=refs['verification.json']['sha256'],
            artifact_controller_sha256=record(__file__)['sha256'],build_wrapper_root='dc48b0ae06522b158ff677d102319c88283031f7',
            build_wrapper_bin='cbcdab40af82035b7cff2c0397ab7861f7b40768')
        manifest['complete_cpp_corpus_contract']=checkpoint['complete_cpp_contract'];manifest['macro_build_origin']=negative
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
        need(manifest['runtime_fingerprint']!=old_runtime['runtime_fingerprint'],'distinct_new_exe_fingerprint')
        check_windows_backend(manifest,manifest['windows_backend']);verify_runtime(manifest)
        builder.check_namespace(rows)
        for ref in refs.values():bound(ref)
        need(builder.binding()[0]['new_corpus']==str(builder.NEW_CORPUS) and
            record(checkpoint['executable']['path'])==roster[builder.EXE],'final_unchanged_input_and_runtime')
        save(OUT/'original-negative-origin.json',negative);save(OUT/'runtime.json',manifest)
        save(OUT/'complete-macro-context.json',dict(kind='axone_P7_complete_cpp_corpus_physical_context',schema_version=1,
            root_commit=own['root_commit'],bin_commit=own['bin_commit'],macro_records=refs,negative_origin=negative,
            corpus_contract=checkpoint['complete_cpp_contract'],complete_input_files=len(rows),runtime_inventory=roster,
            argument_projection=plan,qualified_compiler_helpers=helpers,old_artifact=legacy,
            execution_source_closure=old_runtime['source_closure'],loaded_files_not_yet_observed=True,
            actual_1plus10_still_required=True,scientific_P7_admitted=False))
        state.update(complete=True,kind='axone_P7_complete_cpp_corpus_artifact_receipt',producer_root=own['root_commit'],
            producer_bin=own['bin_commit'],original_build_owner_promoted=False,original_negative_origin=negative,
            complete_cpp_input_files=len(rows),carried_objects=88,listed_cases=16751,runtime_inventory=roster,
            runtime_manifest=dict(path=str(OUT/'runtime.json'),**record(OUT/'runtime.json')),
            runtime_fingerprint=manifest['runtime_fingerprint'],complete_context=dict(path=str(OUT/'complete-macro-context.json'),
            **record(OUT/'complete-macro-context.json')),actual_1plus10_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True
    # Builder may fail before import: keep the failure receipt independent.
    raw=(json.dumps(state,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB,'proof_budget')
    with (OUT/'verification.json').open('xb') as stream:stream.write(raw)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'arguments');OUT.mkdir(exist_ok=False)
    sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=7200) as owned:job=owned.wait()
    with (OUT/'owner.json').open('x',encoding='utf-8') as stream:json.dump(job,stream,sort_keys=True,indent=2);stream.write('\n')
    return 0 if natural(job) else 1


if __name__=='__main__':raise SystemExit(main())

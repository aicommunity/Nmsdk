"""Bind closed465/new macro02 to physical P7 controls without old-owner fiction.

The legacy guard remains an independent historical-input check. The new
context has the actual new EXE, corpus and fingerprint. Generic capture and
aggregate checks are retained, using a distinct explicit preflight request.
"""
import copy
import importlib.util
from pathlib import Path
from types import FunctionType,SimpleNamespace
import sys

C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
ARTIFACT=D/'Reviews/p7-artifact465-01'
RUNTIME=D/'Reviews/p7-complete-corpus-macro463-build-02/runtime'
CORPUS=Path(r'C:\Projects\axp7-fade7f5a20c4-02')
FINGERPRINT='5eed0136ae0b2f571044fa78b5b668d21f9c1781821f822ea40bfb5a7bbcca82'
EXE='Test_PulseLib_StorageComponents.exe'


def need(condition,reason):
    if not condition:raise ValueError('P7_complete_runtime_'+reason)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def accepted(owner,proof,identity,manifest,context,old,bridge,natural):
    need(natural(owner) and owner['process_times']['creation_filetime']==identity['creation_filetime']=='134413352226490424' and
        owner['process_times']['exit_filetime']=='134413358332912825' and identity['pid']==1724 and
        owner['job_name']==identity['job_name']==r'Local\AxoneWorker-76490cc5-9809-4b9a-addb-8a503b959c1d','closed465_identity')
    need(proof['kind']=='axone_P7_complete_cpp_corpus_artifact_receipt' and proof['complete'] is True and proof['finished'] is True and
        proof['producer_root']=='dc74f83de6f6443677a3acaf0c527678e3927eb6' and
        proof['producer_bin']=='4051a4cf144d4f5f4be62f150ca837fb6fa06dcf' and
        proof['new_source_tests']==dict(tests_run=8,failures=0,errors=0,skipped=0) and proof['complete_cpp_input_files']==36958 and
        proof['carried_objects']==88 and proof['listed_cases']==16751 and proof['original_build_owner_promoted'] is False and
        all(proof[k] is False for k in ('compiler_executed','executable_invoked','models_executed',
            'old_source_suites_repeated','native_execution_allowed','scientific_P7_admitted')),'real_artifact_scope')
    bridge.identity(manifest)
    need(proof['runtime_fingerprint']==manifest['runtime_fingerprint']==FINGERPRINT and
        manifest['runtime_fingerprint']!=old['artifact_fingerprint'] and
        context['kind']=='axone_P7_complete_cpp_corpus_physical_context' and context['schema_version']==1 and
        context['root_commit']==proof['producer_root'] and context['bin_commit']==proof['producer_bin'] and
        context['complete_input_files']==36958 and context['scientific_P7_admitted'] is False and
        context['loaded_files_not_yet_observed'] is True and context['actual_1plus10_still_required'] is True,
        'distinct_new_artifact')
    negative=proof['original_negative_origin']
    need(negative==context['negative_origin']==manifest['macro_build_origin'] and
        negative['original_build_owner_complete'] is False and negative['original_build_natural_closure'] is False and
        negative['original_build_execution']=='descendants_remaining' and negative['original_forced_helper']['pid']==12736 and
        negative['original_forced_helper']['creation_filetime']=='134413345465871750' and
        negative['compiler_returncode']==negative['linker_returncode']==negative['listing_returncode']==0 and
        negative['codegen_reused_without_recompilation'] is True,'unpromoted_negative464')
    inventory=bridge.inventory(proof['runtime_inventory'])
    need(inventory==context['runtime_inventory'] and set(inventory)==set(old['runtime_inventory']) and
        all(inventory[n]==old['runtime_inventory'][n] for n in inventory if n!=EXE) and
        inventory[EXE]!=old['runtime_inventory'][EXE] and
        inventory[EXE]==dict(bytes=34078720,sha256='7224aa1bb83a6c00d440e3fdefd9c661476b6f39a9572abb0a860cae94b5acd1'),
        'only_new_exe_in_runtime')
    bridge.manifest_files(manifest,bridge.win(str(RUNTIME)),inventory)
    flags=manifest['build_flags']
    need(flags['common_corpus_directory']==str(CORPUS) and flags['role']=='axon_full_bound_p7_complete_cpp_corpus' and
        flags['build_origin']=='retained_complete_macro_after_vctip_wait_failure' and
        flags['build_wrapper_root']=='dc48b0ae06522b158ff677d102319c88283031f7' and
        flags['build_wrapper_bin']=='cbcdab40af82035b7cff2c0397ab7861f7b40768' and
        flags['original_build_owner_complete']==flags['original_build_natural_closure']=='false' and
        manifest['source_closure']==context['execution_source_closure']==old['source_closure'] and
        manifest['compiler']==old['compiler'] and manifest['windows_backend']==old['windows_backend'] and
        all(flags[k]==v for k,v in old['base_flags'].items()),'new_macro_same_base_profile')
    ctx=copy.deepcopy(old)
    ctx.update(kind='axone_complete_cpp_P7_artifact_control_runtime_bridge',artifact_fingerprint=FINGERPRINT,
        runtime_inventory=inventory,common_corpus_directory=str(CORPUS),artifact_loader_environment=manifest['loader_environment'],
        closed_artifact465_natural_owner_required=True,negative_macro464_preserved=True)
    return ctx


def preflight(spec,io,*,legacy_guard):
    need(set(spec)=={'kind','schema_version','legacy_request','artifact465'} and
        spec['kind']=='axone_P7_complete_macro_control_request' and spec['schema_version']==1,'explicit_request')
    old=legacy_guard.preflight(spec['legacy_request'],io);refs=spec['artifact465']
    need(set(refs)=={'owner','proof','identity','runtime','context','source','controller'},'exact465_references')
    owner,proof,identity,manifest,context,source=[io.bound(refs[k]) for k in ('owner','proof','identity','runtime','context','source')]
    need(proof['runtime_manifest']==refs['runtime'] and proof['complete_context']==refs['context'] and
        source['root_commit']==proof['producer_root'] and source['bin_commit']==proof['producer_bin'] and
        refs['controller']['bytes']==source['entry_record']['bytes'] and
        refs['controller']['sha256']==source['entry_record']['sha256'],'artifact_source_and_outputs')
    io.hash_bound(refs['controller'])
    ctx=accepted(owner,proof,identity,manifest,context,old['context'],legacy_guard.bridge,legacy_guard.natural)
    builder=load('P7_complete466_qualified_macro_builder',C/'build-complete-corpus463-02.py')
    reader=load('P7_complete466_qualified_artifact_reader',refs['controller']['path'])
    unused,policy=reader.declaration(builder)
    need(context['macro_records']==policy['macro_records'],'same_original_macro_evidence')
    docs=[io.bound(context['macro_records'][n]) for n in ('owner.json','verification.json')]
    docs.append(io.json(str(C/'p7-complete-macro463-job-02/owned-process.json')))
    docs.extend(io.bound(context['macro_records'][n]) for n in ('compiler-auxiliary-timeout.json','compiler-auxiliary-lifecycle.json',
        'codegen-checkpoint.json','linked-inventory.json','compile-result.json','link-result.json','listing-result.json'))
    need(reader.origin(docs)==context['negative_origin'],'same_actual_negative_origin')
    contract,rows=builder.complete_inputs();builder.check_namespace(rows)
    need(len(rows)==36958 and contract['directory']==str(CORPUS) and
        docs[5]['complete_cpp_contract']==context['corpus_contract']==manifest['complete_cpp_corpus_contract'],
        'full_compiled_input_namespace')
    inputs=io.bound(context['macro_records']['input-records.json'])
    for path,ref in {**inputs['carried_inputs'],**inputs['tools']}.items():
        io.hash_bound(dict(path=path,**ref))
    for key in ('object','executable'):io.hash_bound(docs[5][key])
    need(io.runtime(str(RUNTIME))==ctx['runtime_inventory'] and io.source(ctx['source_root'])==ctx['source_closure'],
        'physical_new_runtime_and_source')
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    verify_runtime(manifest)
    before=copy.deepcopy(old);before.update(context=ctx,legacy_artifact_context=copy.deepcopy(old['context']),
        closed_artifact465_and_negative464_bound=True,
        legacy_artifact451_dependency_check_retained=True,complete_cpp_input_files=36958,
        complete_macro_records=copy.deepcopy(context['macro_records']))
    before['input_references'].update({'complete465_'+k:v for k,v in refs.items()})
    before['prospective_control_fingerprint']=legacy_guard.bridge.prospective_gate(ctx,
        str(D/'Runtime'/(before['control_family']+'-s0-01')),loader_environment=ctx['artifact_loader_environment'])['runtime_fingerprint']
    for ref in refs.values():io.hash_bound(ref)
    return before


def facade(legacy_guard):
    """Keep every original postflight statement; resolve its preflight dynamically."""
    value=SimpleNamespace(bridge=legacy_guard.bridge)
    value.preflight=lambda spec,io:preflight(spec,io,legacy_guard=legacy_guard)
    namespace=dict(legacy_guard.postflight.__globals__)
    namespace['preflight']=lambda *args,**kwargs:value.preflight(*args,**kwargs)
    value.postflight=FunctionType(legacy_guard.postflight.__code__,namespace,'postflight',
        legacy_guard.postflight.__defaults__,legacy_guard.postflight.__closure__)
    return value

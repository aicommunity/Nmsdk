"""Qualify P4 analysis accounting/cache storage on .15, without neuron models."""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH='work/axone_timelearner/67-main-matrix-execution';QUEUED='2e062a6f901144f91a81a82396f0f8a24e550445'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/';SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
OWN=[SCRIPTS+n for n in ('main_capacity.py','main_analysis_storage.py','test_main_analysis_storage.py','windows_owned_worker.py',
    'windows_worker_probe.py','test_main_phase_dispatch.py','test_main_execution.py','Analyze-Server15MainTraining.py',
    'bind_main_axone_training.py','main_canonical_phase.py','main_evaluation_lineage.py','main_training_audit.py',
    'main_execution_budget.py','run_main_axone_case.py','run_main_axone_canonical_case.py','Run-Server15NativeGate.py',
    'Seal-Server15Attempt.py','Prepare-Server15MainAnalysisStorage.py')]
OWN+=['Docs/StructTrain/AxoneTimeLearner/MainMatrixExecutionStorageProtocol.ru.md']
DISPATCH_OWN=[SCRIPTS+n for n in ('main_training_claim.py','run_main_matrix_case.py','run_main_matrix_batch.py','test_main_matrix_dispatch.py')]
DISPATCH_OWN+=['Docs/StructTrain/AxoneTimeLearner/MainMatrixPipelineProtocol.ru.md']
CONTROLLER_OWN=[SCRIPTS+n for n in ('main_matrix_publication.py','test_main_matrix_publication.py',
    'Validate-Server15MainMatrix.ps1','Launch-Server15MainMatrix.ps1')]
CONTROLLER_OWN+=['Docs/StructTrain/AxoneTimeLearner/MainMatrixControllerProtocol.ru.md']

def need(value,reason):
    if not value:raise RuntimeError(reason)
def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def git(repo,*args,payload=None):
    p=subprocess.run([GIT,'-C',str(repo),*args],input=payload,capture_output=True)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-2000:]);return p.stdout

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--branch',choices=(BRANCH,'work/axone_timelearner/68-main-matrix-dispatch',
        'work/axone_timelearner/69-main-matrix-controller',
        'work/axone_timelearner/75-scientific-group-admission',
        'work/axone_timelearner/76-main-native-group',
        'work/axone_timelearner/77-main-group-controller',
        'work/axone_timelearner/78-local-evaluation-group-profile',
        'work/axone_timelearner/79-local-evaluation-group-admission',
        'work/axone_timelearner/80-local-evaluation-native-groups',
        'work/axone_timelearner/81-local-evaluation-group-controller'),default=BRANCH)
    p.add_argument('--input-bundle-checks',action='store_true')
    p.add_argument('--main-group-checks',action='store_true')
    p.add_argument('--native-group-checks',action='store_true')
    p.add_argument('--group-controller-checks',action='store_true')
    p.add_argument('--dispatch-checks',action='store_true');p.add_argument('--controller-checks',action='store_true');a=p.parse_args()
    need(not a.controller_checks or a.dispatch_checks,'main_controller_requires_dispatch_checks')
    need(not a.main_group_checks or (a.input_bundle_checks and a.controller_checks and a.dispatch_checks),
         'main_group_requires_prior_pipeline_checks')
    need(not a.native_group_checks or a.main_group_checks,'main_native_group_requires_slot_checks')
    need(not a.group_controller_checks or a.native_group_checks,'main_group_controller_requires_group_checks')
    sys.dont_write_bytecode=True;need(socket.gethostname().upper()=='AQUA3060','main_storage_server15')
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'main_storage_fresh_control_output');out.mkdir()
    result={'kind':'axone_main_pipeline_source_preparation','schema_version':1,'analysis_complete':False,'root_commit':a.root_commit,
        'models_executed':False,'native_build_started':False,'runtime_conditions_bound':0,'scientific_matrix_complete':False,
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',a.branch);git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+a.branch)
        modules={p:git(ROOT,'ls-tree',a.root_commit,p).decode().split()[2] for p in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
        for prefix in modules:git(ROOT/prefix,'fetch','--quiet','--no-recurse-submodules','origin',a.branch)
        def location(name,commit=a.root_commit):
            for prefix in modules:
                if name.startswith(prefix+'/'):
                    head=modules[prefix] if commit==a.root_commit else git(ROOT,'ls-tree',commit,prefix).decode().split()[2]
                    return ROOT/prefix,head,name[len(prefix)+1:]
            return ROOT,commit,name
        def blob(name,commit=a.root_commit):
            repo,head,relative=location(name,commit);return git(repo,'show',head+':'+relative)
        recipes=[json.loads(blob(BASE+'protocols/'+n)) for n in ('P4-main-axone-admission-v6.json','P4-main-axone-training-source-v1.json')]
        names=set(OWN)|{r['workspace_path'] for recipe in recipes for r in recipe['source_records']}
        if a.dispatch_checks:names|=set(DISPATCH_OWN)
        if a.controller_checks:names|=set(CONTROLLER_OWN)
        if a.input_bundle_checks:
            names|={SCRIPTS+'native_input_bundle.py',SCRIPTS+'test_native_input_bundle.py',
                'Docs/StructTrain/AxoneTimeLearner/NativeInputBundleProtocol.ru.md',
                'Docs/StructTrain/AxoneTimeLearner/ScientificGroupAdmissionProtocol.ru.md'}
        if a.main_group_checks:
            names|={SCRIPTS+n for n in ('main_group_admission.py','test_main_group_admission.py',
                'native_group_admission.py','test_native_group_admission.py','native_group_probe.py',
                'windows_group_reservation.py','windows_group_coordinator.py')}
            names.add('Docs/StructTrain/AxoneTimeLearner/MainGroupAdmissionProtocol.ru.md')
        if a.native_group_checks:
            names|={SCRIPTS+n for n in ('run_main_native_group.py','run_main_group_batch.py',
                'main_native_group_state.py','test_main_native_group.py')}
            names.add('Docs/StructTrain/AxoneTimeLearner/MainNativeGroupProtocol.ru.md')
        if a.group_controller_checks:
            names|={SCRIPTS+n for n in ('main_group_matrix_publication.py','test_main_group_publication.py',
                'Validate-Server15MainGroupMatrix.ps1','Launch-Server15MainGroupMatrix.ps1')}
            names.add('Docs/StructTrain/AxoneTimeLearner/MainGroupMatrixControllerProtocol.ru.md')
        if a.controller_checks:names.add(BASE+'P4/main-axone-training-index.json')
        names|={BASE+'protocols/'+n for n in ('P4-main-axone-admission-v1.json','P4-main-axone-admission-v6.json','P4-main-axone-training-source-v1.json')}
        manifest=json.loads(blob(BASE+'P4/main-matrix-inputs-v1/manifest.json'))
        names|={r['workspace_path'] for r in manifest['cases'] if '/axone_' in r['workspace_path']}
        names|={n for n in git(ROOT,'ls-tree','-r','--name-only',a.root_commit,'Scripts/StructTrain/TimeLearner').decode().splitlines() if n.endswith('.py')}
        groups={};source=out/'source';source.mkdir();parsed=0
        for name in sorted(names):
            repo,head,relative=location(name);groups.setdefault((repo,head),[]).append((name,relative))
        for (repo,head),items in groups.items():
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+rel+'\n' for _,rel in items).encode());offset=0
            for name,_ in items:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','main_storage_missing_blob:'+name)
                size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
                if name.endswith('.py'):ast.parse(payload,filename=name);parsed+=1
        before={p.relative_to(source).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in source.rglob('*') if p.is_file()}
        need((source/SCRIPTS/'Prepare-Server15MainAnalysisStorage.py').read_bytes()==Path(__file__).read_bytes(),'main_pipeline_unregistered_preparer')
        compared=[]
        for r in recipes[0]['source_records']:
            name=r['workspace_path']
            if name.endswith(('.cpp','.h','.inc')) or name.endswith('CMakeLists.txt'):
                need((source/name).read_bytes().replace(b'\r\n',b'\n')==blob(name,QUEUED).replace(b'\r\n',b'\n'),'main_storage_queued_Cpp_changed:'+name)
                compared.append(name)
        trees={}
        for prefix in ('Libraries/Nmsdk-PulseLib','Rdk'):
            head=git(ROOT,'ls-tree',QUEUED,prefix).decode().split()[2]
            tree=git(ROOT/prefix,'rev-parse',head+'^{tree}').decode().strip()
            need(tree==git(ROOT/prefix,'rev-parse',modules[prefix]+'^{tree}').decode().strip(),'main_storage_queued_library_changed')
            trees[prefix]=tree
        result['queued_profile_compatibility']={'queued_root':QUEUED,'Cpp_records':len(compared),'production_library_trees':trees,
            'native_admission_executed_by_this_check':False}
        tests=out/'tests';tests.mkdir();prefix='p4-analysis-unit-'+a.root_commit[:8]+'-01'
        native_fixture_root=None
        if a.main_group_checks:
            native_fixture_root=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Experiments')/('mga-'+a.root_commit[:8]+'-01')
            need(not native_fixture_root.exists(),'main_group_fresh_kernel_fixture_root');native_fixture_root.mkdir()
        env=dict(os.environ,AXONE_MAIN_EXECUTION_TEST_ROOT=str(tests),AXONE_MAIN_PHASE_SOURCE_ROOT=str(source),
            AXONE_MAIN_PIPELINE_TEST_ROOT=str(tests),AXONE_MAIN_PIPELINE_ROOT_COMMIT=a.root_commit,AXONE_MAIN_PIPELINE_DATA_ID=prefix,
            AXONE_INPUT_BUNDLE_TEST_ROOT=str(tests))
        if native_fixture_root is not None:env['AXONE_NATIVE_GROUP_ADMISSION_TEST_ROOT']=str(native_fixture_root)
        checks=[]
        inventory=[('test_main_analysis_storage.py',16),('test_main_phase_dispatch.py',10),('test_main_execution.py',16)]
        if a.dispatch_checks:inventory.append(('test_main_matrix_dispatch.py',16))
        if a.controller_checks:inventory.append(('test_main_matrix_publication.py',16))
        if a.input_bundle_checks:inventory.append(('test_native_input_bundle.py',21))
        if a.main_group_checks:inventory += [('test_main_group_admission.py',24),('test_native_group_admission.py',10)]
        if a.native_group_checks:inventory.append(('test_main_native_group.py',24))
        if a.group_controller_checks:inventory.append(('test_main_group_publication.py',20))
        for script,count in inventory:
            q=subprocess.run([sys.executable,'-I','-S','-B',str(source/SCRIPTS/script)],capture_output=True,env=env,timeout=600)
            (out/(script+'.stdout.log')).write_bytes(q.stdout);(out/(script+'.stderr.log')).write_bytes(q.stderr)
            need(q.returncode==0 and ('Ran '+str(count)+' tests').encode() in q.stderr and b'skipped=' not in q.stderr,
                'main_storage_tests_failed:'+script+':'+q.stderr.decode(errors='replace')[-4000:])
            checks.append({'script':script,'passed':True,'tests':count,'neuronal_models_executed':False})
        if a.controller_checks:
            parsers=['Validate-Server15MainMatrix.ps1','Launch-Server15MainMatrix.ps1']
            if a.group_controller_checks:parsers+=['Validate-Server15MainGroupMatrix.ps1','Launch-Server15MainGroupMatrix.ps1']
            for name in parsers:
                path=source/SCRIPTS/name
                code="$tokens=$null;$errors=$null;[Management.Automation.Language.Parser]::ParseFile('"+str(path)+"',[ref]$tokens,[ref]$errors)|Out-Null;if($errors.Count){$errors|Out-String;exit 1}"
                q=subprocess.run(['powershell.exe','-NoProfile','-Command',code],capture_output=True,timeout=60)
                (out/(name+'.parse.stdout.log')).write_bytes(q.stdout);(out/(name+'.parse.stderr.log')).write_bytes(q.stderr)
                need(q.returncode==0,'main_controller_PowerShell_syntax:'+name)
                checks.append({'script':name,'passed':True,'PowerShell_syntax_only':True,'neuronal_models_executed':False})
        jobs=[json.loads(p.read_bytes()) for p in tests.glob('job-*/result.json')]
        need(len(jobs)==2 and len({j['job_name'] for j in jobs})==2 and all(j['all_processes_closed'] is True for j in jobs),'main_storage_two_actual_service_jobs_closed')
        if native_fixture_root is not None:
            ledgers=list(native_fixture_root.rglob('ledger.json'))
            allocations=[r for p in ledgers for r in json.loads(p.read_bytes())['allocations']]
            need(len(ledgers)==10 and not list(native_fixture_root.rglob('*.group-active.json')) and
                 all(r['state']=='closed' for r in allocations),'main_group_legacy_kernel_fixture_closure')
            result.update(native_admission_fixture_root=str(native_fixture_root),native_admission_registries=len(ledgers),
                          native_admission_closed_groups=len(allocations),actual_scientific_group_cases_executed=0,
                          positive_scientific_group_admission_exercised=False)
        after={p.relative_to(source).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in source.rglob('*') if p.is_file()}
        need(before==after,'main_storage_source_namespace_changed')
        records=[{'workspace_path':n,'canonical_lf_bytes':len((source/n).read_bytes().replace(b'\r\n',b'\n')),
            'canonical_lf_sha256':hashlib.sha256((source/n).read_bytes().replace(b'\r\n',b'\n')).hexdigest()} for n in sorted(names)]
        declaration={'kind':'axone_main_analysis_storage_source_declaration','schema_version':1,'runtime_execution_allowed':False,
            'conditions':260,'canonical_cases':60,'heterogeneous_cases':200,'source_records':records,'neuronal_models_executed':False,
            'scientific_matrix_complete':False,'queued_profile_root':QUEUED}
        generated_name='P4-main-matrix-pipeline-source-v1.json' if a.dispatch_checks else 'P4-main-analysis-storage-source-v1.json'
        if a.controller_checks:generated_name='P4-main-matrix-controller-source-v1.json'
        if a.input_bundle_checks:generated_name='P4-main-input-bundle-source-v1.json'
        if a.main_group_checks:generated_name='P4-main-group-admission-source-v1.json'
        if a.native_group_checks:generated_name='P4-main-native-group-source-v1.json'
        if a.group_controller_checks:generated_name='P4-main-group-controller-source-v1.json'
        if a.dispatch_checks:declaration.update(kind='axone_main_matrix_pipeline_source_declaration',persistent_primary_claims=True,
            canonical_phase_precedes_heterogeneous=True,analysis_failure_replays_native=False)
        if a.controller_checks:declaration.update(kind='axone_main_matrix_controller_source_declaration',
            publication_required_before_execution_build=True,existing_SDKs_mutated=False,
            controller_waits_exact_resource_predecessor=True,main_native_cases_executed=0)
        if a.input_bundle_checks:declaration.update(kind='axone_main_input_bundle_source_declaration',
            native_input_role_limit=8,maximum_bundled_members=32,maximum_bundled_source_bytes=32*1024**2,
            scientific_group_dispatch_accepted=False,exact_original_and_staged_bytes_checked=True)
        if a.main_group_checks:declaration.update(kind='axone_main_group_admission_source_declaration',
            group_workers=10,native_memory_bytes=1024**3,requires_actual_ten_control=True,
            historical_qualification_scope_unchanged=True,positive_scientific_group_admission_exercised=False)
        if a.native_group_checks:declaration.update(kind='axone_main_native_group_source_declaration',
            canonical_native_groups=6,heterogeneous_native_groups=20,reader_parallelism=1,
            atomic_group_capacity_reservations=True,first_reader_reexecutes_native=False,
            partial_native_group_automatically_retried=False,scientific_group_workflow_executed=False)
        if a.group_controller_checks:declaration.update(kind='axone_main_group_controller_source_declaration',
            controller_waits_exact_ten_worker_predecessor=True,publication_before_execution_build=True,
            publication_mode='ten-native-one-reader-v1',legacy_serial_publication_consumed=False)
        if a.branch in ('work/axone_timelearner/78-local-evaluation-group-profile',
                        'work/axone_timelearner/79-local-evaluation-group-admission',
                        'work/axone_timelearner/80-local-evaluation-native-groups',
        'work/axone_timelearner/81-local-evaluation-group-controller'):
            generated_name='P4-shared-evaluation-profile-regression-source-v1.json'
            declaration.update(kind='axone_shared_evaluation_profile_regression_source_declaration',
                new_P4_controller_launched=False,legacy_frozen_controllers_unchanged=True)
        generated=out/generated_name;generated.write_bytes(encoded(declaration))
        result.update(analysis_complete=True,module_commits=modules,source_files=len(before),python_AST_files=parsed,checks=checks,
            service_jobs=jobs,actual_main_cases_executed=0,source_declaration={'bytes':generated.stat().st_size,'sha256':hashlib.sha256(generated.read_bytes()).hexdigest()})
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_bytes(encoded(result));print(json.dumps({k:result.get(k) for k in ('analysis_complete','root_commit','error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())

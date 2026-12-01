"""Freeze fifty P6 source declarations and check data/guards on server .15."""
from __future__ import annotations
import argparse
import ast
import base64
from contextlib import redirect_stdout
from copy import deepcopy
import hashlib
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback
import zipfile

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CONTROL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH='work/axone_timelearner/51-p5-reader-lineage';SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
def need(value,reason):
    if not value:raise RuntimeError(reason)
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def git(repo,*args,payload=None):
    env=dict(os.environ,GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    p=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],input=payload,capture_output=True,env=env)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-3000:]);return p.stdout

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--branch',choices=(BRANCH,'work/axone_timelearner/71-local-evaluation-pipeline',
        'work/axone_timelearner/72-local-evaluation-matrix',
        'work/axone_timelearner/78-local-evaluation-group-profile',
        'work/axone_timelearner/79-local-evaluation-group-admission',
        'work/axone_timelearner/80-local-evaluation-native-groups',
        'work/axone_timelearner/81-local-evaluation-group-controller'),default=BRANCH)
    p.add_argument('--shared-group-profile',action='store_true')
    p.add_argument('--group-admission-checks',action='store_true')
    p.add_argument('--group-execution-checks',action='store_true')
    p.add_argument('--group-controller-checks',action='store_true')
    p.add_argument('--pipeline-checks',action='store_true');p.add_argument('--matrix-checks',action='store_true');a=p.parse_args();sys.dont_write_bytecode=True
    need(not a.matrix_checks or a.pipeline_checks,'local_matrix_requires_pipeline_checks')
    need(not a.shared_group_profile or (a.matrix_checks and a.pipeline_checks and
        a.branch in ('work/axone_timelearner/78-local-evaluation-group-profile',
                     'work/axone_timelearner/79-local-evaluation-group-admission',
                     'work/axone_timelearner/80-local-evaluation-native-groups',
        'work/axone_timelearner/81-local-evaluation-group-controller')),'local_shared_profile_requires_full_matrix_checks')
    need(not a.group_admission_checks or (a.shared_group_profile and
        a.branch in ('work/axone_timelearner/79-local-evaluation-group-admission',
                     'work/axone_timelearner/80-local-evaluation-native-groups',
        'work/axone_timelearner/81-local-evaluation-group-controller')),'local_group_admission_requires_shared_profile')
    need(not a.group_execution_checks or (a.group_admission_checks and
        a.branch in ('work/axone_timelearner/80-local-evaluation-native-groups',
                     'work/axone_timelearner/81-local-evaluation-group-controller')),'local_group_execution_requires_slot_admission')
    need(not a.group_controller_checks or (a.group_execution_checks and a.branch=='work/axone_timelearner/81-local-evaluation-group-controller'),
        'local_group_controller_requires_execution_checks')
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'server15_and_exact_source_required')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'fresh_P6_source_namespace_required');out.mkdir()
    result={'kind':'axone_all_spans_local_m4_evaluation_source_preparation','schema_version':1,'analysis_complete':False,
        'models_executed':False,'native_controller_started':False,'runtime_binding_created':False,'root_commit':a.root_commit,
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'checks':[]}
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',a.branch);git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+a.branch)
        modules={}
        for prefix in ('Bin','Libraries/Nmsdk-PulseLib','Rdk'):
            git(ROOT/prefix,'fetch','--quiet','--no-recurse-submodules','origin',a.branch)
            modules[prefix]=git(ROOT,'ls-tree',a.root_commit,prefix).decode().split()[2]
        source=out/'source';source.mkdir()
        def location(name):
            for prefix,head in modules.items():
                if name.startswith(prefix+'/'):return ROOT/prefix,head,name[len(prefix)+1:]
            return ROOT,a.root_commit,name
        def bootstrap(name):
            repo,head,relative=location(name);path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(git(repo,'show',head+':'+relative))
        for name in (SCRIPTS+'all_span_local_evaluation.py',SCRIPTS+'main_evaluation_lineage.py',SCRIPTS+'main_capacity.py',
                     SCRIPTS+'main_execution_budget.py',BASE+'P5/all-spans-local-m4-source-v1/manifest.json'):bootstrap(name)
        gen=load(source/SCRIPTS/'all_span_local_evaluation.py','all_span_eval_source_generator');names=set(gen.source_names(source));groups={}
        if a.pipeline_checks:
            names|={n for n in git(ROOT,'ls-tree','-r','--name-only',a.root_commit,'Scripts/StructTrain/TimeLearner').decode().splitlines() if n.endswith('.py')}
            names.add(gen.SOURCE+'manifest.json')
            names|={gen.SOURCE+r['id']+'.json' for r in gen.h.read(source/(gen.TRAIN+'manifest.json'))['conditions']}
        if a.group_admission_checks:
            names|={SCRIPTS+n for n in ('test_native_group_admission.py','test_main_group_admission.py',
                'windows_group_coordinator.py','native_group_probe.py')}
        for name in names:
            repo,head,relative=location(name);groups.setdefault((repo,head),[]).append((name,relative))
        parsed=0;parsed_powershell=0
        for (repo,head),rows in groups.items():
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+relative+'\n' for name,relative in rows).encode());offset=0
            for name,relative in rows:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','P6_source_blob_missing')
                size=int(header[2]);content=raw[end+1:end+1+size];offset=end+size+2;need(len(content)==size and raw[offset-1:offset]==b'\n','P6_source_blob_truncated')
                if name.endswith('.py'):ast.parse(content,filename=name);parsed+=1
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(content)
                if name.endswith('.ps1'):
                    script="$t=$null;$e=$null;[Management.Automation.Language.Parser]::ParseFile('"+str(path)+"',[ref]$t,[ref]$e)|Out-Null;if($e.Count){$e|Out-String|Write-Output;exit 1}"
                    parsed_script=subprocess.run(['powershell.exe','-NoProfile','-EncodedCommand',base64.b64encode(script.encode('utf-16le')).decode()],capture_output=True,text=True)
                    need(parsed_script.returncode==0,parsed_script.stdout+parsed_script.stderr);parsed_powershell+=1
            need(offset==len(raw),'P6_source_batch_trailing_bytes')
        first=gen.generate(source,out/'generated');second=gen.generate(source,out/'replay')
        need(first==second and len(first)==53,'P6_source_not_reproducible')
        if a.pipeline_checks:
            for name,raw in first.items():
                if name.startswith(gen.SOURCE):need(raw==(source/name).read_bytes(),'local_pipeline_source_inputs_changed:'+name)
        result['checks'].append({'id':'replay_fifty_P6_configs_manifest_and_two_contracts','passed':True})
        prototypes=[json.loads(raw) for name,raw in first.items() if name.startswith(gen.SOURCE) and not name.endswith('/manifest.json')]
        need(len(prototypes)==50 and all(c['runtime_execution_allowed'] is False and c['training_inputs_record'] is None for c in prototypes),'P6_source_fifty_unbound')
        for c in prototypes:
            training=gen.h.read(source/c['training_source_configuration_record']['workspace_path']);corpus=gen.h.read(source/c['corpus_workspace_path'])
            gen.validate(c,training,corpus,True)
        result['checks'].append({'id':'exact_five_duration_training_and_corpus_vectors_for_all_fifty','passed':True})
        first_case=next(c for c in prototypes if c['id']=='span25_uniform_managed')
        training=gen.h.read(source/first_case['training_source_configuration_record']['workspace_path']);corpus=gen.h.read(source/first_case['corpus_workspace_path'])
        for label,mutate in (
            ('changed_duration',lambda c:c.update(span_ms=50)),
            ('changed_input_last_bit',lambda c:c['source_isi_s'].__setitem__(0,math.nextafter(c['source_isi_s'][0],math.inf))),
            ('Test_used_for_selection',lambda c:c.update(test_used_for_selection=True))):
            changed=deepcopy(first_case);mutate(changed)
            try:gen.validate(changed,training,corpus,True)
            except RuntimeError:pass
            else:raise RuntimeError('P6_mutation_accepted:'+label)
            result['checks'].append({'id':'reject_'+label,'passed':True})
        gate=load(source/SCRIPTS/'Run-Server15NativeGate.py','all_span_eval_source_gate')
        declaration=json.loads(first[BASE+'protocols/P6-all-spans-local-m4-evaluation-source-v2.json'])
        try:gate.require_executable_recipe(declaration)
        except RuntimeError as error:need(str(error)=='source_declaration_is_not_executable','P6_source_wrong_refusal')
        else:raise RuntimeError('P6_source_declaration_was_executable')
        result['checks'].append({'id':'reject_source_declaration_before_native_dispatch','passed':True})
        admission=json.loads(first[BASE+'protocols/P6-all-spans-local-m4-evaluation-admission-v2.json'])
        need(len(gate.declared_tests(admission,'','all'))==5,'P6_five_metadata_checks_not_declared')
        result['checks'].append({'id':'declare_five_Cpp_decoder_checks_without_model','passed':True})
        # Runtime-schema and aggregation unit data below contain no fabricated
        # native-pass documents or successful provenance fixtures.
        bridge=deepcopy(first_case);runtime_name=BASE+'P5/all-spans-local-m4-runtime-v1/'+first_case['id']+'.json';bootstrap(runtime_name)
        bridge.update(kind=gen.RUNTIME_KIND,runtime_execution_allowed=True,
            source_prototype_record=gen.source_record(out/'generated',gen.SOURCE+first_case['id']+'.json'),
            training_condition_record=gen.source_record(source,runtime_name),training_condition_sha256=gen.record(source/runtime_name)['sha256'],
            training_inputs_record={'workspace_path':'unit-schema/inputs.json','canonical_lf_bytes':1,'canonical_lf_sha256':'0'*64},
            binding_source_commit=a.root_commit,execution_limits={},resource_forecast_basis={},capacity_policy={},
            dispatch_claim_directory='unit-schema',declaration_admission={},external_data_inputs=[])
        need(gen.source_projection(bridge)==first_case,'P6_runtime_projection_lost_source_fields')
        result['checks'].append({'id':'runtime_projection_retains_exact_source_design','passed':True})
        changed=deepcopy(bridge);changed['source_isi_s'][0]=math.nextafter(changed['source_isi_s'][0],math.inf)
        need(gen.source_projection(changed)!=first_case,'P6_runtime_projection_hid_physical_change')
        result['checks'].append({'id':'runtime_projection_preserves_one_ULP_input_change','passed':True})
        dependencies={bridge[field]['workspace_path']:bridge[field] for field in
            ('source_prototype_record','training_source_configuration_record','corpus_record','training_inputs_record','training_condition_record')}
        gen.require_runtime_dependencies(bridge,dependencies);dependencies.pop(runtime_name)
        try:gen.require_runtime_dependencies(bridge,dependencies)
        except RuntimeError as error:need(str(error)=='local_eval_named_runtime_dependency_missing:training_condition_record','P6_missing_dependency_wrong_refusal')
        else:raise RuntimeError('P6_runtime_training_config_missing_from_protocol_was_accepted')
        result['checks'].append({'id':'reject_missing_named_runtime_training_configuration','passed':True})
        summary=load(source/SCRIPTS/'Analyze-Server15AllSpanLocalEvaluationSummary.py','all_span_eval_source_summary')
        unit_rows=[];configurations={c['id']:c for c in prototypes}
        for c in prototypes:
            trained=c['method']=='managed';span=c['span_ms'];case_id=c['id']
            counts={'TP':1,'FP':0,'FN':0,'TN':256,'target_trials_with_outside_spikes':0}
            historical=dict(counts,TN=7)
            unit_rows.append({'case_id':case_id,'span_ms':span,'method':c['method'],'role':c['role'],'plasticity_enabled':c['plasticity_enabled'],
                'source_corpus_sha256':c['corpus_sha256'],'training_complete':trained,'training_state':'Exact' if trained else 'OutsideTolerance',
                'calibration':{'confirmed':True,'state':'Confirmed','threshold':.1},'classifier_accepted_before_test':trained,
                'diagnostic_evaluation':not trained,'actual_evaluation_windows':317,'actual_samples':317*30001,
                'independent_counts':counts,'historical_counts':historical,'cold_target_replay_all_samples_equal':True,'label_corrections':[],
                'terminal_packet_extra_test_windows':0,'terminal_packet_loss_test_windows':0,
                'parent_native_manifest_sha256':hashlib.sha256(('unit-native-'+str(span)).encode()).hexdigest(),
                'parent_analysis_manifest_sha256':hashlib.sha256(('unit-analysis-'+str(span)).encode()).hexdigest()})
        joined=summary.values(configurations,unit_rows)
        need(joined['condition_count']==50 and joined['classifiers_accepted']==10 and joined['diagnostic_outcomes']==40 and
             joined['actual_windows']==15850 and joined['inferential_pooling_performed'] is False,'P6_summary_lost_negative_outcomes')
        result['checks'].append({'id':'aggregate_fifty_metric_rows_preserving_forty_negative_training_units','passed':True})
        promoted=deepcopy(unit_rows);r=next(r for r in promoted if not r['training_complete']);r.update(classifier_accepted_before_test=True,diagnostic_evaluation=False)
        for label,rows0,reason in (
            ('missing_condition',unit_rows[:-1],'local_eval_summary_all_fifty_required'),
            ('duplicate_condition',unit_rows[:-1]+[unit_rows[0]],'local_eval_summary_all_fifty_required'),
            ('negative_training_promoted',promoted,'local_eval_summary_false_acceptance_or_correction')):
            try:summary.values(configurations,rows0)
            except RuntimeError as error:need(str(error)==reason,'P6_summary_wrong_refusal:'+label)
            else:raise RuntimeError('P6_summary_accepted_'+label)
            result['checks'].append({'id':'reject_summary_'+label,'passed':True})
        seal=load(source/SCRIPTS/'Seal-Server15Attempt.py','all_span_eval_source_archive')
        for label,native in (('canonical_two','canonical-pilot-full-379222ec-01'),('common_fourteen','common-conditions-full-89d084b1-01')):
            try:
                with redirect_stdout(io.StringIO()):
                    gen.parent(DATA,DATA/f'Seals/{native}/pointer.archive.json',
                        DATA/'Seals/canonical-pilot-full-379222ec-01-analysis-03/pointer.archive.json',
                        DATA/'Seals/cold-feedback-full-fb3d6681-01-analysis-01/pointer.archive.json',seal)
            except RuntimeError as error:need(str(error)=='local_eval_real_full_span_training_required','P6_wrong_actual_parent_refusal:'+str(error))
            else:raise RuntimeError('P6_accepted_wrong_actual_training_parent')
            result['checks'].append({'id':'reject_real_closed_'+label+'_as_P5_span_batch','passed':True})
        claims=load(source/SCRIPTS/'main_evaluation_claim.py','all_span_eval_source_claims')
        registry=out/'unit-only-claims';registry.mkdir()
        binding={'case_id':'span25_unit','native_pointer':{'manifest_sha256':'1'*64},'archive':{'raw_sha256':'2'*64}}
        claims.acquire(registry,'span25_unit',binding,'a'*40,'unit-first',protocol_id=gen.PROTOCOL)
        try:claims.acquire(registry,'span25_unit',binding,'b'*40,'unit-metadata-change',protocol_id=gen.PROTOCOL)
        except ValueError as error:need(str(error)=='main_eval_primary_already_claimed_no_retry','P6_claim_wrong_refusal')
        else:raise RuntimeError('P6_metadata_change_released_primary_claim')
        result['checks'].append({'id':'metadata_change_cannot_repeat_local_P6_primary_unit','passed':True})
        reader_check=subprocess.run([sys.executable,'-I','-S','-B',str(source/SCRIPTS/'Test-Server15P5ReaderRegistration.py'),
            '--output',str(out/'registered-reader-check.json')],capture_output=True,text=True,timeout=600)
        need(reader_check.returncode==0,'P6_registered_reader_check_failed:'+reader_check.stdout[-1000:]+reader_check.stderr[-3000:])
        reader_result=json.loads((out/'registered-reader-check.json').read_bytes())
        need(reader_result['analysis_complete'] is True and reader_result['models_executed'] is False and
            len(reader_result['checks'])==14,'P6_registered_reader_check_incomplete')
        result['checks'].append({'id':'actual_repaired_span25_parent_and_twelve_provenance_mutations','passed':True})
        result['registered_reader_lineage_check']=reader_result
        need(len(result['checks'])==18 and all(c['passed'] for c in result['checks']),'P6_source_check_inventory')
        if a.pipeline_checks:
            need((source/SCRIPTS/'Prepare-Server15AllSpanEvaluationSource.py').read_bytes()==Path(__file__).read_bytes(),'local_pipeline_unregistered_preparer')
            queued='039cc70ef5406b62e54f9e1208ce9a4a7dc756f1' if a.shared_group_profile else '73fcb55b2439c7c1717393b53e7c42ffbcd570a6'
            compared=[];trees={}
            for name in sorted(names):
                if not (name.endswith(('.cpp','.h','.inc')) or name.endswith('CMakeLists.txt')):continue
                repo,_,relative=location(name);prefix=next((v for v in modules if name.startswith(v+'/')),None)
                old=git(ROOT,'ls-tree',queued,prefix).decode().split()[2] if prefix else queued
                need((source/name).read_bytes().replace(b'\r\n',b'\n')==git(repo,'show',old+':'+relative).replace(b'\r\n',b'\n'),
                    'local_pipeline_queued_Cpp_changed:'+name);compared.append(name)
            for prefix in ('Libraries/Nmsdk-PulseLib','Rdk'):
                old=git(ROOT,'ls-tree',queued,prefix).decode().split()[2]
                tree=git(ROOT/prefix,'rev-parse',old+'^{tree}').decode().strip()
                need(tree==git(ROOT/prefix,'rev-parse',modules[prefix]+'^{tree}').decode().strip(),'local_pipeline_queued_library_changed')
                trees[prefix]=tree
            result['queued_profile_compatibility']={'queued_root':queued,'Cpp_records':len(compared),'production_library_trees':trees,
                'native_admission_executed_by_this_check':False}
            names.add(runtime_name)  # The earlier projection check bootstraps this real fixture.
            before={p.relative_to(source).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in source.rglob('*') if p.is_file()}
            tests=out/'pipeline-tests';tests.mkdir();owned=out/'owned-worker-tests';owned.mkdir()
            env=dict(os.environ,AXONE_LOCAL_PIPELINE_TEST_ROOT=str(tests),AXONE_LOCAL_PIPELINE_SOURCE_ROOT=str(source),
                AXONE_OWNED_WORKER_TEST_ROOT=str(owned))
            checks=[]
            inventory=[('test_local_evaluation_pipeline.py',16),('test_windows_owned_worker.py',15)]
            if a.matrix_checks:inventory.append(('test_local_evaluation_batch.py',16))
            if a.group_admission_checks:
                local_group=out/'local-group-tests';local_group.mkdir()
                native_group=DATA/'Experiments'/('p6ga-'+a.root_commit[:8]+'-01')
                need(not native_group.exists(),'local_group_fresh_kernel_fixture_root');native_group.mkdir()
                env.update(AXONE_LOCAL_GROUP_TEST_ROOT=str(local_group),AXONE_NATIVE_GROUP_ADMISSION_TEST_ROOT=str(native_group),
                    AXONE_MAIN_PHASE_SOURCE_ROOT=str(source))
                inventory += [('test_local_evaluation_group_admission.py',22),('test_main_group_admission.py',24),
                              ('test_native_group_admission.py',10)]
                if a.group_execution_checks:inventory.append(('test_local_evaluation_native_groups.py',24))
                if a.group_controller_checks:inventory.append(('test_local_evaluation_group_publication.py',25))
            for script,count in inventory:
                q=subprocess.run([sys.executable,'-I','-S','-B',str(source/SCRIPTS/script)],capture_output=True,env=env,timeout=600)
                (out/(script+'.stdout.log')).write_bytes(q.stdout);(out/(script+'.stderr.log')).write_bytes(q.stderr)
                need(q.returncode==0 and ('Ran '+str(count)+' tests').encode() in q.stderr and b'skipped=' not in q.stderr,
                    'local_pipeline_tests_failed:'+script+':'+q.stderr.decode(errors='replace')[-4000:])
                checks.append({'script':script,'tests':count,'passed':True,'neuronal_models_executed':False})
            after={p.relative_to(source).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in source.rglob('*') if p.is_file()}
            need(before==after,'local_pipeline_qualification_changed_source')
            result['pipeline_checks']=checks;result['source_files']=len(before)
            records=[gen.source_record(source,name) for name in sorted(names)]
            declaration={'kind':'axone_local_evaluation_pipeline_source_declaration','schema_version':1,'runtime_execution_allowed':False,
                'conditions':50,'spans_ms':list(gen.SPANS),'new_training':False,'classification_executed':False,
                'source_records':records,'neuronal_models_executed':False,'scientific_matrix_complete':False}
            filename='P6-local-evaluation-pipeline-source-v1.json'
            if a.matrix_checks:
                declaration.update(kind='axone_local_evaluation_matrix_source_declaration',
                    condition_order=[f'span{s}_{state}_{method}' for s in gen.SPANS for state in ('uniform','hetero') for method in
                        ('managed','teacher_plastic','teacher_frozen','activity_plastic','activity_frozen')],
                    independent_fifty_outcome_join_required=True,native_replay_on_resume=False)
                filename='P6-local-evaluation-matrix-source-v1.json'
            raw=gen.encoded(declaration);(out/filename).write_bytes(raw)
            result['pipeline_source_declaration']={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
            result['kind']='axone_local_evaluation_pipeline_source_preparation'
            if a.matrix_checks:result['kind']='axone_local_evaluation_matrix_source_preparation'
            if a.shared_group_profile:
                result.update(shared_group_profile_candidate=True,historical_decoder_admission_reused=False,
                    current_profile_five_case_admission_still_required=True,local_group_dispatch_executed=False)
                filename='P6-local-evaluation-shared-profile-source-v1.json'
                declaration.update(kind='axone_local_evaluation_shared_profile_source_declaration',
                    current_profile_five_case_admission_required=True,historical_decoder_admission_reused=False,
                    target_native_workers=10,local_group_dispatch_implemented=False,
                    compiled_profile_root=queued,production_library_trees=trees)
                # Replace only the metadata declaration; the fifty source
                # configurations remain byte-identical to their prior design.
                raw=(json.dumps(declaration,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
                need(len(raw)<=1024**2,'local_shared_profile_source_size')
                (out/filename).write_bytes(raw)
                result['source_declaration']={'name':filename,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
            if a.group_admission_checks:
                filename='P6-local-evaluation-group-admission-source-v1.json'
                declaration.update(kind='axone_local_evaluation_group_admission_source_declaration',
                    group_slot_admission_implemented=True,local_group_dispatch_implemented=False,
                    group_resource_profile='local-evaluation-ten-native-1GiB-v1',
                    actual_ten_worker_control_still_required=True,scientific_execution_authorized=False)
                raw=gen.encoded(declaration);need(len(raw)<=1024**2,'local_group_admission_source_size')
                (out/filename).write_bytes(raw)
                result.update(group_admission_checks_complete=True,scientific_execution_authorized=False,
                    source_declaration={'name':filename,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
            if a.group_execution_checks:
                filename='P6-local-evaluation-native-groups-source-v1.json'
                declaration.update(kind='axone_local_evaluation_native_groups_source_declaration',
                    local_group_dispatch_implemented=True,native_groups=5,reader_parallelism=1,
                    independent_fifty_outcome_join_required=True,native_replay_on_resume=False)
                raw=gen.encoded(declaration);need(len(raw)<=1024**2,'local_native_groups_source_size')
                (out/filename).write_bytes(raw)
                result.update(group_execution_checks_complete=True,
                    source_declaration={'name':filename,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
            if a.group_controller_checks:
                filename='P6-local-evaluation-group-controller-source-v1.json'
                declaration.update(kind='axone_local_evaluation_group_controller_source_declaration',
                    shared_profile_decoder_sdk_root=queued,generated_runtime_files=57,
                    publication_required_before_execution_build=True,execution_mode='ten-native-one-reader-v1')
                raw=gen.encoded(declaration);need(len(raw)<=1024**2,'local_group_controller_source_size')
                (out/filename).write_bytes(raw)
                result.update(group_controller_checks_complete=True,
                    source_declaration={'name':filename,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
        bundle=out/'all-span-local-evaluation-source-v2.zip'
        with zipfile.ZipFile(bundle,'x',zipfile.ZIP_DEFLATED) as z:
            for name in sorted(first):z.write(out/'generated'/name,name)
        result.update(analysis_complete=True,source_modules=modules,parsed_python=parsed,parsed_powershell=parsed_powershell,tests_run=18,skipped=0,errors=0,
            condition_count=50,maximum_evaluation_windows=15850,files=sorted(first),replay_bytewise_equal=True,
            bundle={'path':str(bundle),'bytes':bundle.stat().st_size,'sha256':hashlib.sha256(bundle.read_bytes()).hexdigest()})
    except Exception as error:result.update(error=str(error),traceback=traceback.format_exc())
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','tests_run','parsed_python','condition_count','bundle','error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())

from pathlib import Path
import os,json,ast,hashlib,shutil,re,subprocess
T=Path(os.environ['TEMP']).resolve();D=T/'Jump12-observer-sdk-pair-20261202-controls';assert(D/'preparation.json').is_file()and not(D/'request.json').exists()
p=json.loads((D/'preparation.json').read_bytes());old=json.loads((T/'Jump12-observer-profiles-sdk-20261130-controls/request.json').read_bytes());inputs=json.loads((T/'tl-observer-baseline-functional-inputs-20261202.json').read_bytes())
raw=(T/'tl-observer-sdk-pair-worker-20261202.py').read_bytes();ast.parse(raw,feature_version=(3,10));(D/'worker.py').write_bytes(raw)
baseline=json.loads((T/'Jump12-observer-functional-baseline16-20261202-controls/request.json').read_bytes());expected=baseline['expected_test_ids']+['ClassicBranchL1L201At2k20k/NativeObserverCost.BoundedCachedReadsMatchIndependentActualIdentity/'+str(i)for i in range(8)]+['ClassicBranchL1CompleteL201PrefixAt2k20k/NativeObserverDynamicCost.ActualNativeTicksRetainIndependentIdentityParityAndReportReadCounts/'+str(i)for i in range(8)]
assert len(expected)==len(set(expected))==32
job='Jump12-observer-sdk-pair-20261202';options={**old['configure_options'],'CMAKE_EXPORT_COMPILE_COMMANDS':'ON'}
q=dict(kind='timelearner_observer_isolated_sdk_pair',schema_version=1,job_id=job,unit='timelearner-'+job,base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/frozen-cadence-91d2b4f25720-20261201',actor_commit='91d2b4f25720f25c21a8e919597b017febb35465',worker_sha256=hashlib.sha256(raw).hexdigest(),
 assets={f.name:hashlib.sha256(f.read_bytes()).hexdigest()for f in D.iterdir()if f.is_file()and f.name!='worker.py'},
 bound_inputs=[p['old_packet_source']['old_declaration'],p['old_packet_source']['data_marker'],*old['tools'][0:0]],
 old_packet_root=old['old_packet_root'],old_declaration=p['old_packet_source']['old_declaration'],gtest_source=old['gtest_source'],cmake=old['cmake'],configure_options=options,make_wrapper_sha256=old['make_wrapper_sha256'],loader_environment=inputs['loader_environment'],old_runtime_directory='/home/user/Nmsdk-builds/Jump12-observer-profiles-sdk-20261130/runtime',
 variants={label:dict(source='/home/user/Nmsdk-operators/observer-'+label+'-Pulse'+('0d'if label=='baseline'else'd7')+'-20261202',build='/home/user/Nmsdk-builds/'+job+'/'+label+'/build',runtime='/home/user/Nmsdk-builds/'+job+'/'+label+'/runtime',root_commit=p[label+'_root'],pulse_commit='0d001c5cd3d658bd96c6d49efc3bcda8d4fcfdb8'if label=='baseline'else p['candidate_PulseLib'],root_projection=label+'-root.json',pulse_projection=None if label=='baseline'else'candidate-pulse.json')for label in ['baseline','candidate']},
 predecessor_output='/home/user/Nmsdk-experiments/readbacks/Jump12-observer-functional-baseline16-20261202',predecessor_unit='timelearner-Jump12-observer-functional-baseline16-20261202.service',predecessor_invocation_id='df441d53fa394fdb9b3ff69a6c5bc451',
 expected_test_ids=expected,controller_memory_bytes=8*1024**3,native_memory_bytes=4*1024**3,maximum_wait_seconds=180000,maximum_active_seconds=64800,maximum_output_bytes=12*1024**3,minimum_free_bytes=32*1024**3,
 source_root_commit=subprocess.check_output(['git','-C','E:/Science-Repo/nmsdk-probe-budget-boundary','rev-parse','HEAD'],text=True).strip(),new_Train=False,whole_burst_480ms_AB_acceptance_pending=True)
q['bound_inputs'] += [t['record']for t in old['tools']]
q['bound_inputs'].append(next(r for r in old['bound_inputs']if r['path'].endswith('/cmake/nmsdk-make.sh')))
for v in q['variants'].values():assert v['source']!=inputs['source_closure']['root']['head']
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,root_baseline=p['baseline_root'],root_candidate=p['candidate_root'],native_tests_per_variant=len(expected),aggregate_reserved_memory_GiB=12,controller_GiB=8,native_GiB=4,maximum_new_files_GiB=12,minimum_free_GiB=32,new_Train=False)))

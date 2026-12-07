from pathlib import Path
import sys,os,re,json,hashlib,subprocess,ast
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
binding=json.loads((T/'tl-C0-prebuilt-runtime-bindings-20261202.json').read_bytes());decl=json.loads((T/'tl-runtime-transition16-dispatch-20261202.json').read_bytes());head=decl['request']['actor_commit']
selection=json.loads((R/'Docs/StructTrain/TimeLearner/AlgorithmRequirementNativeSelection-20261202.json').read_bytes());old_ids={n for r in selection['leaves'].values()for n in r['expected_test_ids']}
groups={};sources={}
for role,stem in [('class_images','ClassImages'),('native_lifecycle','LifecycleContracts'),('native_roundtrip','ModelRoundtrip'),('legacy_policy','LegacyController'),('environment_frequency','ControllerCompatibility')]:
 path='Tests/Integration/Libraries/Test_PulseLib_'+stem+'.cpp';raw=subprocess.check_output(['git','-C',str(R),'show','c1d8c1bbdf05b0f7b880de015060f9690344559d:'+path]);s=raw.decode('utf8');names=[a+'.'+b for a,b in re.findall(r'\bTEST(?:_F)?\s*\(\s*(\w+)\s*,\s*(\w+)\s*\)',s)];assert not(set(names)&old_ids)
 groups[role]=dict(expected_test_ids=names);sources[path]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),literal_tests=len(names))
assert sum(len(v['expected_test_ids'])for v in groups.values())==49
job='Jump12-native-lifecycle-storage-roundtrip49-20261202';D=T/(job+'-controls');D.mkdir();worker='''from pathlib import Path
import sys,json
sys.dont_write_bytecode=True
request=Path(sys.argv[1]).resolve(strict=True);q=json.loads(request.read_bytes());sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.linux_prebuilt_gate_cohort import main
main([str(request),*sys.argv[2:]])
''';ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
q=dict(kind='timelearner_prebuilt_native_gate_cohort',schema_version=1,base='/home/user/Nmsdk-experiments',job_id=job,unit='timelearner-'+job,actor=decl['request']['actor'],actor_commit=head,source_root=binding['source_root'],runtime=binding['runtime'],cmake_cache=binding['cmake_cache']['path'],cmake_cache_record=binding['cmake_cache'],concurrency=4,controller_memory_bytes=2*1024**3,worker_memory_bytes=512*1024**2,native_memory_bytes=2560*1024**2,maximum_output_bytes=8*1024**3,minimum_free_bytes=32*1024**3,native_wall_seconds=3600,maximum_campaign_seconds=7200,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),groups=groups,selected_test_count=49,overlap_with_algorithm836=0,selection_source_files=sources,excluded_corpus_dependent_PostTune=True,full_plan_matrix_accepted=False,new_scientific_Train=False)
(D/'request.json').write_text(json.dumps(q,indent=2),'utf8');launch=control_dispatch('12',q['base'],job,D,memory=q['controller_memory_bytes'],wall=9000);v=dict(request=q,launch=launch);(T/'tl-native-lifecycle49-dispatch-20261202.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(dict(job_id=job,launch=launch,selected_tests=49,groups={k:len(v['expected_test_ids'])for k,v in groups.items()},aggregate_memory_GiB=14,source_root=binding['source_root'],native_source_root_commit='c1d8c1bbdf05b0f7b880de015060f9690344559d')))

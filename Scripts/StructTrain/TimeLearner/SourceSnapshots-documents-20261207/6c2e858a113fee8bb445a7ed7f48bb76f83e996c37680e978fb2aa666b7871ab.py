from pathlib import Path
import json,os,sys,unittest
c=Path(sys.argv[1]);index=int(sys.argv[2]);d=json.loads((c/'specification.json').read_bytes());b=Path(d['base']);actor=Path(d['actor']);out=Path(d['output']);case=d['cases'][index];leaf=out/case['id']
sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.frozen_physical_iti_study import run_case
from Scripts.StructTrain.TimeLearner.runtime import file_record
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
registry=Reservations.open_existing(b/'resource-reservations.sqlite3');assert not registry.managed_units
resources=[dict(path=str(p),access=a)for p,a in((actor,'read'),(Path(d['source_manifest']).parent,'read'),(c,'read'),(leaf,'write'))]
lease=registry.reserve(case['job_id'],resources,ttl_seconds=9600,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=2*1024**3));write(leaf/'reservation.json',lease)
if index==0:
 fixture=leaf/'fixture';fixture.mkdir();source=Path(d['source_manifest']).parent/'input/job.json';os.link(source,fixture/'job.json');(fixture/'runtime.json').write_bytes((c/'runtime.json').read_bytes());os.environ['TIMELEARNER_ITI_SOURCE']=str(fixture)
 suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_frozen_physical_iti_design');assert suite.countTestCases()==6
 with(leaf/'design-tests.log').open('w',encoding='utf-8')as f:result=unittest.TextTestRunner(stream=f,verbosity=2).run(suite)
 assert result.wasSuccessful()and not result.skipped;write(leaf/'design-tests.json',dict(tests=6,failures=0,errors=0,skipped=0,actual_count_model_fixture=True))
declaration=json.loads((c/'source-declaration.json').read_bytes())
result=run_case(declaration,c/'runtime.json',leaf/'measurement',run_id=case['run_id'],rotation=1,cadence='short',reset_policy=case['reset_policy'],maximum_wall_seconds=7200,process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=2*1024**3,tasks=64,cooperative_capture=True))
job=json.loads((leaf/'measurement/job.json').read_bytes());assert job['sha256']==case['job_sha256']and result['condition_fingerprint']==case['condition_fingerprint']and result['design']==case['design']
write(leaf/'worker-terminal.json',dict(execution='completed',validity='valid',counts=result['counts'],condition_fingerprint=result['condition_fingerprint'],training_performed=False,threshold_selected=False,scientific_verdict=None))

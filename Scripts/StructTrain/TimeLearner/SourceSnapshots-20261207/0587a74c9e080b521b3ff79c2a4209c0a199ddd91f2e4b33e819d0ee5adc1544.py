from pathlib import Path
from datetime import datetime,timezone
import ctypes as C, json, shutil, sys
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-measured-count-native-win-a3'
sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_characterization import prepare_job
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
c=b/'controls/windows-branch-measured-count-comparison-a1';d=json.loads((c/'comparison-declaration.json').read_bytes())
job=json.loads((c/'job.json').read_bytes());old=b/'controls/windows-branch-count-m4-a3'
spec=json.loads((old/'specification.json').read_bytes());initial=json.loads((Path(spec['output'])/'preflight/native/initial-state.json').read_bytes())
runtime=json.loads((old/'runtime.json').read_bytes());new=json.loads((b/'jobs/windows-measured-count-native114-a3/runtime.json').read_bytes())
api=_Windows();m=api.Memory();m.length=C.sizeof(m);api.check(api.memory_status(C.byref(m)))
probes=[]
for i in range(4):
    p=prepare_job(job,i,'measured-count-initial-reference/input'+str(i),maximum_wall_seconds=900)
    probes.append(dict(index=i,sha256=p['sha256'],schema_version=p['schema_version'],probe=p['probe'],model_unchanged=p['model']==job['configuration']['model']))
print(json.dumps(dict(observed_utc=datetime.now(timezone.utc).isoformat(),declaration=d,job_schema=job['schema_version'],
    model=job['configuration']['model'],configuration_keys=list(job['configuration']),
    baseline_controls_files=sorted(p.name for p in old.iterdir() if p.is_file()),
    original_N0_job_sha256=json.loads((old/'job.json').read_bytes())['sha256'],
    runtime_old_executable=runtime['executable'],runtime_old_source_closure=runtime['source_closure'],
    old_sdk_source=spec['sdk_source'],new_test_runtime_source_closure=new['source_closure'],
    new_test_runtime_executable=new['executable'],initial_revision=initial['identity']['sha256'],
    initial_node_count=len(initial['identity']['model']['nodes']),
    free_bytes=shutil.disk_usage(b).free,available_memory_bytes=int(m.available_physical),probes=probes,
    native_execution_started=False,scientific_verdict=None)))

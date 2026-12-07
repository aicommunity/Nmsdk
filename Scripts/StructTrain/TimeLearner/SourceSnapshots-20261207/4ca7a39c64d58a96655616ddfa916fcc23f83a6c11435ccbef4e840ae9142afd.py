from pathlib import Path
import sys,os,json,traceback,subprocess
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());root=Path(q['source']);sys.path.insert(0,str(root));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_conversion,run
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 before=_source_snapshot(root,q['root_commit']);write(out/'source-before.json',before)
 assert file_record(Path(q['source_model']['path']))==q['source_model']and file_record(Path(q['runtime']['path']))==q['runtime']
 original=load(Path(q['source_training']));assert original['training_outcome']=='invalid_observation'and not original['completed_boundary']
 model=load(Path(q['source_model']['path']));assert model['model_revision']=='e4f8ed1c32287f77d8770d96423728f02cc983d29c2e84177db35f51823f28b9'and model['source_boundary']['state_kind']=='diagnostic'
 plan=dict(kind='timelearner_prepared_physical_conversion_plan',schema_version=1,source_data=q['source_model'],runtime_manifest=q['runtime'],sdk_source=str(root),python_source=str(root),controls=q['conversion_controls'],inputs=q['conversion_inputs'],output=q['conversion_output'],job_id='branch-count24-identity-conversion-fr451',conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
 write(out/'conversion-plan.json',plan);prepare_conversion(out/'conversion-plan.json');target=Path(q['conversion_controls']);(target/'.gitattributes').write_bytes(b'* -text\n')
 for args in[['init','-b','codex/branch-count24-native-conversion-fr451'],['config','gc.auto','0'],['config','maintenance.auto','false'],['config','user.name','TimeLearner Agent'],['config','user.email','timelearner@local'],['add','.'],['commit','-m','Declare native identity conversion of actual stopped Branch without training certificate']]:subprocess.run(['git','-C',str(target),*args],check=True,capture_output=True)
 run(target);terminal=load(Path(q['conversion_output'])/'terminal.json');assert terminal['physical_roundtrip_verified']and not terminal['training_certificate_transferred']and not terminal['calibration_confirmed']
 after=_source_snapshot(root,q['root_commit']);assert before==after;write(out/'source-after.json',after);assert file_record(Path(q['source_model']['path']))==q['source_model']
 write(out/'terminal.json',dict(execution='completed',physical_roundtrip_verified=True,source_training_outcome='invalid_observation',completed_training_boundary=False,source_model=q['source_model'],recognition_model=file_record(Path(q['conversion_output'])/'native/model.json'),conversion_controls_commit=subprocess.check_output(['git','-C',str(target),'rev-parse','HEAD']).decode().strip(),classification_performed=False,training_certificate_transferred=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise

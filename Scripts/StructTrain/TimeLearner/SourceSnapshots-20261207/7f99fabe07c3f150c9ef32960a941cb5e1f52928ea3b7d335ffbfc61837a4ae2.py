from tl_remote_api_20261130 import *
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');decl=json.loads((R/'Docs/StructTrain/TimeLearner/AdditionalPhysicsMatrixDeclaration-20261129.json').read_bytes());source=json.loads((T/'rs-candidate-short-continuous-target-first-elder11-20261130-controls/request.json').read_bytes());j='Elder-additional-storage-eight-fresh-native-preflights-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();(D/'declaration.json').write_bytes((R/'Docs/StructTrain/TimeLearner/AdditionalPhysicsMatrixDeclaration-20261129.json').read_bytes());seen={}
for case in decl['cases']:
 if case['topology']in seen:continue
 record=case['source_model_spec_file'];raw=Path(record['path']).read_bytes();assert len(raw)==record['bytes']and hashlib.sha256(raw).hexdigest()==record['sha256'];(D/(case['topology']+'-original-job.json')).write_bytes(raw);seen[case['topology']]=record
w=r'''from pathlib import Path
from copy import deepcopy
import datetime,gc,hashlib,json,math,os,shutil,sys,threading,time,traceback,xml.etree.ElementTree as ET
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);arc=Path(q['archive']);sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES,create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job,run_job
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.TimeLearner.recognition_evidence import _physical

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10))
def boolean(node,name):
 p=node['parameters'][name];assert p['binding']is False and p['data']['type']=='boolean'and type(p['data']['value'])is bool;return p['data']['value']
def close(a,b):return math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-20)
def check_graph(identity,recipe):
 assert identity['valid'];nodes=identity['model']['nodes'];by={n['path']:n for n in nodes};assert len(by)==len(nodes)and all(int(n['frequency_hz'])==2000 for n in nodes);assert not any('LTMembrane'in n['path']for n in nodes);root=by['$'];assert not boolean(root,'UseElementDefaults')and _physical(root,'MembraneCapacity')==0 and root['parameters']['LTMembraneClassName']['data']['value']=='';assert _physical(by['$.LTZone'],'Threshold')==100.;counts=dict(membranes=0,channels=0,synapses=0)
 for node in nodes:
  base=node['path'].rsplit('.',1)[-1];params=node['parameters']
  if'ExcChannelClassName'in params and'InhChannelClassName'in params:
   assert boolean(node,'UseAveragePotential')and close(_physical(node,'FeedbackGain'),recipe['body']['feedbackGain']);counts['membranes']+=1
  for role in ['Exc','Inh']:
   if base==role+'Channel':
    p=recipe['body']['excChannel'if role=='Exc'else'inhChannel'];assert close(_physical(node,'Capacity'),p['capacity'])and close(_physical(node,'Resistance'),p['resistance'])and close(_physical(node,'RestingResistance'),p['restingResistance'])and close(_physical(node,'FBResistance'),1e7)and _physical(node,'Type')==(-1 if role=='Exc'else 1);counts['channels']+=1
   if base.startswith(role+'Synapse'):
    p=recipe['body']['excSynapse'if role=='Exc'else'inhSynapse'];mapping=dict(Resistance='resistance',SecretionTC='secretionTC',DissociationTC='dissociationTC',TypicalPulseDuration='pulseDuration',PulseAmplitude='pulseAmplitude',InhibitionCoeff='inhibitionCoefficient');assert all(close(_physical(node,key),p[value])for key,value in mapping.items())and _physical(node,'Type')==(-1 if role=='Exc'else 1);assert boolean(node,'UsePulseSignal')==p['usePulseSignal']and boolean(node,'UsePresynapticInhibition')==p['usePresynapticInhibition'];counts['synapses']+=1
 assert counts['membranes']>=2 and counts['channels']==2*counts['membranes']and counts['synapses']>=2*counts['membranes'];return counts
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'];assert shutil.disk_usage(B).free>=2*1024**3+320*1024**2
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(arc,'read'),(Path(q['sdk']),'read'),(Path(load(Path(q['runtime']))['executable']['path']).parent,'read'),(O,'write')]]),ttl_seconds=600,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=320*1024**2));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);begun=time.monotonic();last=[0.]

def guard(state=None):
 if time.monotonic()-last[0]<2:return
 last[0]=time.monotonic();assert not(C/'cancel.request').exists()and time.monotonic()-begun<12000 and shutil.disk_usage(B).free>=2*1024**3 and _allocated_output_bytes(O)<=320*1024**2;pool.heartbeat(lease['token'],ttl_seconds=600)
try:
 catalogue=arc/q['profile_catalogue'];cr=file_record(catalogue);assert cr['sha256']==q['profile_catalogue_sha256'];cat=load(catalogue);assert cat['tests']==cat['profile_archives']==3;packet=O/'packet';packet.mkdir();shutil.copyfile(resolve(cat['bundle'],arc),packet/'bundle.json');write(packet/'primary.tar.xz.archive.json',cat['primary']);restoration=restore_native_bundle(packet/'bundle.json',O/'restored',compatibility=RETAIN_ALIASES);assert restoration['archive_members_verified']==cat['members'];write(O/'restoration.json',restoration);restored=O/'restored';xml=ET.parse(restored/'fixture/tests.xml').getroot();tests=xml.findall('.//testcase');assert len(tests)==3 and all(not n.findall('failure')and not n.findall('error')and not n.findall('skipped')for n in tests);declaration=load(C/'declaration.json');recipes={r['id']:r['recipe']for r in declaration['profiles']};rt=Path(q['runtime']);rr=file_record(rt);assert rr['sha256']==q['runtime_sha256']and source_closure(Path(q['sdk']))==load(rt)['source_closure'];results=[]
 for index,case in enumerate(declaration['cases']):
  template=C/(case['topology']+'-original-job.json');tr=file_record(template);assert tr['sha256']==case['source_model_spec_file']['sha256'];original=load(template);job=deepcopy(original);job['configuration']['run_id']=q['job_id']+'/'+case['id'];job['configuration']['model']=case['native_model_spec'];recipe=recipes[case['profile_id']]
  if case['profile_id']=='fast3':profile=original['profile_archives'][0];assert profile['sha256']=='83a9d0aaa4ca8276db68193305269f7ad5f9938a8d6dbf076b5c1d7ef5821c21'
  else:profile=load(restored/'fixture/profiles'/(recipe['name']+'.json'))
  job['profile_archives']=[profile];job['sha256']=digest({k:v for k,v in job.items()if k!='sha256'});baseline=deepcopy(original['configuration']['model']);model=deepcopy(job['configuration']['model']);baseline.pop('neuron_class');model.pop('neuron_class');assert baseline==model;validate_job('preflight',job);case_root=O/case['id'];case_root.mkdir();jp=case_root/'job.json';write(jp,job);(O/'progress.json').write_text(json.dumps(dict(completed=len(results),declared=8,case=case['id'],phase='fresh-native-preflight',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+chr(10));r=run_job('preflight',jp,None,rt,case_root/'native-run',900,process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=4*1024**3,tasks=64,cooperative_capture=True),job_source_transport=TRANSPORT,monitor=guard);assert r['execution']=='completed'and r['validity']=='valid';initial=load(case_root/'native-run/native/initial-state.json');counts=check_graph(initial['identity'],recipe);row=dict(id=case['id'],profile_id=case['profile_id'],topology=case['topology'],run_manifest=file_record(case_root/'native-run/run-manifest.json'),initial_state=file_record(case_root/'native-run/native/initial-state.json'),effective_child_physics=counts,frequency_all_children_hz=2000,LT_membrane_present=False,initial_threshold=100.,training_started=False,model_ticks=0,fresh_process_registration_and_construction=True,saved_instance_full_roundtrip_not_claimed=True);write(case_root/'effective-readback.json',row);results.append(row);del r,job,profile,initial;gc.collect();guard()
 assert len(results)==8 and file_record(catalogue)==cr and file_record(rt)==rr and _source_snapshot(A,q['actor_commit'])==before;report=dict(kind='timelearner_additional_storage_profiles_eight_fresh_native_preflights',schema_version=1,profile_fixture_archive=cr,profile_fixture_archive_members_verified=restoration['archive_members_verified'],fixture_tests_checked=3,cases=results,legacy_waveform_equivalence_checked=False,new_profile_reference_capture_completed=False,ready_for_Train=False,saved_instance_full_roundtrip_checked=False,training_performed=False,scientific_verdict=None);write(O/'report.json',report);write(O/'terminal.json',dict(execution='completed',cases=8,report=file_record(O/'report.json'),independent_publication_pending=True,legacy_waveform_and_actual_profile_reference_capture_pending=True,new_scientific_Train=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),no_automatic_native_retry=True));raise
finally:pool.release(lease['token'],note='Fresh process profile registration and construction only; no training or existing runtime changes.')
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(job_id=j,unit='timelearner-'+j,base='/home/user/timelearner-refactor',actor=source['actor'],actor_commit=source['actor_commit'],sdk=source['sdk'],runtime=source['runtime'],runtime_sha256=source['runtime_sha256'],archive='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',profile_catalogue='experiments/2026-11-30/M40-additional-storage-profile-three-native-fixtures-20261130.json',profile_catalogue_sha256='57a50a2eff9a317c648b1bf8f782a64b778a4db24969aa2d36ed31ded8c6f5d3',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(control_dispatch('11',q['base'],j,D,memory=2*1024**3,wall=13000))

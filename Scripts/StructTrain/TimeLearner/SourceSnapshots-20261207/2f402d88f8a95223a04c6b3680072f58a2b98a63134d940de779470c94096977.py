ASAN=False
from pathlib import Path
import os,sys,subprocess,json,traceback,time,hashlib,tarfile
base=Path('/media/user/Data/TimeLearnerRefactor' if ASAN else '/home/user/timelearner-refactor');label='asan' if ASAN else 'normal'
root='8f0a6bded6a5a9692cc480e6fac79b8414a7dbeb';native_root='a42ff9a0aa8cf1641f87fec1524a272b5430aa5f'
out=base/('readbacks/s03-native-probe-matched-'+label+'-a1');out.mkdir(exist_ok=False)
sdk=base/('analysis-native-stopped-readers-'+label+'-a1');source=base/('readbacks/s03-native-probe-stopped-'+label+'-a3')
study=base/('readbacks/s07-stock-failure-production-visual-a1/restored/study' if ASAN else 'readbacks/s07-stock-threshold-pair-normal-a3/study')
def write(n,v):
 p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
write('owned-supervisor.json',{'pid':os.getpid(),'start_ticks':Path('/proc',str(os.getpid()),'stat').read_text().rsplit(') ',1)[1].split()[19]});(out/'producer.py').write_bytes(Path(__file__).read_bytes());passed=False
try:
 assert subprocess.check_output(['git','-C',str(sdk),'rev-parse','HEAD'],text=True).strip()==root
 assert json.loads((source/'terminal.json').read_text())['status']=='passed'
 owner=json.loads((source/'owned-supervisor.json').read_text())
 try:assert Path('/proc',str(owner['pid']),'stat').read_text().rsplit(') ',1)[1].split()[19]!=owner['start_ticks']
 except FileNotFoundError:pass
 sys.path.insert(0,str(sdk));os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['ASAN_OPTIONS']='detect_leaks=0'
 for k in ['LD_LIBRARY_PATH','QT_PLUGIN_PATH']:os.environ.pop(k,None)
 from Scripts.StructTrain.TimeLearner.native_characterization import prepare_stopped_job,audit_execution
 from Scripts.StructTrain.TimeLearner.stopped_evidence import load_case
 from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job,audit_run_manifest
 from Scripts.StructTrain.TimeLearner.n1_protocol_robustness import _inventory
 from Scripts.StructTrain.TimeLearner.native_evidence import load
 manifest=load(source/'runtime.json');write('runtime.json',manifest);runtime=Path(manifest['executable']['path']).parent;before=_inventory(runtime)
 (out/'jobs').mkdir();(out/'runs').mkdir();rows=[]
 # Closed original results are immutable. Share their ordinary files locally,
 # without rerunning or claiming additional independent scientific attempts.
 prior=_inventory(source/'runs')
 for row in load(source/'index.json')['rows']:
  old=source/'runs'/row['name'];new=out/'runs'/row['name'];new.mkdir()
  for p in old.rglob('*'):
   if p.is_file() and not p.is_symlink():
    target=new/p.relative_to(old);target.parent.mkdir(parents=True,exist_ok=True);os.link(p,target)
  rows.append({**row,'reused_original_readback':str(old),'native_rerun':False})
 for topology in ['Classic','Branch']:
  name=topology+'-threshold-training100';package=study/'runs'/name/'native/train_stopped_state.json';case=load_case(package)
  owners=[0,1,2] if topology=='Branch' else [0];index=2 if topology=='Branch' else 0
  changes=[{'input_index':i,'resistance':case[0]['trained_inputs'][i]['resistance']} for i in owners]
  variant='matched-control';name=name+'-'+variant
  job=prepare_stopped_job(case,index,name,resistance_intervention=changes);write('jobs/'+name+'.json',job)
  result=run_job('probe',out/'jobs'/(name+'.json'),package,out/'runtime.json',out/'runs'/name,960)
  assert result['validity']=='valid',(result['execution'],result['validity'])
  assert audit_run_manifest(out/'runs'/name/'run-manifest.json')['run_evidence_consistent']
  audit=audit_execution(out/'runs'/name/'native');assert audit['execution']=='completed'
  packet=load(out/'runs'/name/'native/probe_trial_1.json');begin=packet['observation']['specification']['begin']
  other=load(out/'runs'/(topology+'-threshold-training100-resistance')/'native/probe_trial_1.json')
  assert begin==other['observation']['specification']['begin']
  rows.append({'name':name,'branch':topology=='Branch','variant':variant,'source_package_sha256':case[0]['sha256'],
               'input_index':index,'physical_bank_owners':owners,'native_rerun':True,'observation_valid':audit['observation_valid'],
               'model_time_begin':begin,'waves':[{'channel':a['channel'],'count':len(a['waves']),'validity':a['validity']} for a in packet['observation']['burst_assignments']]})
  write('index.json',{'rows':rows});print('MATCHED',rows[-1],flush=True)
 assert prior==_inventory(source/'runs') and before==_inventory(runtime)
 write('source-and-runtime-unchanged.json',{'original_run_files':len(prior),'same':True});passed=True
except BaseException as e:write('exception.json',{'reason':str(e),'traceback':traceback.format_exc()})
finally:
 write('terminal.json',{'status':'passed' if passed else 'not_accepted','root':root,'native_root':native_root,'scientific_verdict':None})
 hashes={p.relative_to(sdk).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (sdk/'Scripts/StructTrain/TimeLearner').rglob('*') if p.is_file() and '__pycache__' not in p.parts};write('source-hashes.json',hashes)
 files={p.relative_to(out).as_posix():p for p in out.rglob('*') if p.is_file() and not p.is_symlink()};records={n:{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for n,p in files.items()}
 with tarfile.open(out/'primary.tar.xz','w:xz',preset=3) as archive:
  for n,p in files.items():archive.add(p,arcname=n,recursive=False)
 archive=out/'primary.tar.xz';write('bundle.json',{'kind':'native_stopped_matched_probe_controls','root':root,'native_root':native_root,'members':records,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'archive_bytes':archive.stat().st_size,'acceptance_status':'passed' if passed else 'not_accepted','scientific_verdict':None})
 print('CLOSED',passed,flush=True)

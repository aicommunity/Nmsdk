from pathlib import Path
import os,sys,json,subprocess,hashlib,tarfile,traceback,threading,time,shutil,io
base=Path('/home/user/timelearner-refactor');source=base/'source-asymrm-guard-retirement-a1';out=base/'readbacks/s09-asymrm-guard-retirement-elder-a1';out.mkdir(exist_ok=False)
root='f1f785adb81189cae738c6b651a7c4c4acae21f1';before='27d6e4b05263da4c76be3a920aa4270ae3ec4713';child='36f4ce6ae4cdbea90240dced08425fdf64f3bcf7';oldchild='918ae5e1a2d6085b9ff148f7162eb9e744126592'
sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1';sys.path.insert(0,str(source));os.nice(10)
def write(n,v):(out/n).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def git(repo,*a,data=None):return subprocess.check_output(['git','-C',str(repo),*a],input=data).decode().strip()
def raw(repo,rev,path):return subprocess.check_output(['git','-C',str(repo),'show',rev+':'+path])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
write('owned-supervisor.json',{'pid':os.getpid(),'start_ticks':Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],'metadata_only':True,'root':root});(out/'producer.py').write_bytes(Path(__file__).read_bytes())
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
registry=Reservations.open_existing(base/'resource-reservations.sqlite3');token=None;stop=threading.Event();thread=None;errors=[];passed=False
try:
 assert shutil.disk_usage(base).free>=64*1024**2
 import sqlite3,socket
 connection=sqlite3.connect('file:'+str(base/'resource-reservations.sqlite3')+'?mode=ro',uri=True)
 try:
  connection.execute('PRAGMA query_only=ON');connection.execute('BEGIN')
  metadata=dict(connection.execute('SELECT key,value FROM metadata'))
  assert metadata['schema_version'] in ('1','2') and metadata['worker_host']==socket.gethostname()
  held=[r for row in connection.execute("SELECT resources FROM leases WHERE state='held'") for r in json.loads(row[0])]
  write('global-registry-readonly.json',{'metadata':metadata,'held_resources':held,'opened_readonly':True,'policy_modified':False})
 finally:connection.close()
 for p in [source,out]:
  for r in held:
   q=Path(r['canonical_path']);assert not p.is_relative_to(q) and not q.is_relative_to(p),str(q)
 write('isolation.json',{'no_overlap_with_held_global_resources':True,'source_private_no_alternates':not(source/'.git/objects/info/alternates').exists(),'native_models_executed':0,'global_capacity_or_slot_changed':False,'own_bounded_memory_bytes':512*1024**2})
 lease=registry.reserve(out.name,[{'path':str(source),'access':'write'},{'path':str(out),'access':'write'}],ttl_seconds=120,**({} if registry.capacity is None else {'demands':{'slots':1,'memory_bytes':256*1024**2,'disk_bytes':64*1024**2}}));token=lease['token'];write('reservation.json',lease)
 def heartbeat():
  while not stop.wait(20):
   try:registry.heartbeat(token,ttl_seconds=120);registry.validate_paths(token)
   except BaseException as error:errors.append(str(error));return
 thread=threading.Thread(target=heartbeat,daemon=True);thread.start()
 assert git(source,'rev-parse','HEAD')==root
 manifest=json.loads(raw(source,root,'Docs/StructTrain/TimeLearner/script_migration.json'));assert len(manifest['retired_files'])+len(manifest['moved_files'])==245 and not manifest['complete']
 retired=[r for r in manifest['retired_files'] if r['repository']=='Bin' and r['old_path'].startswith('Configs/SpikeSamples/StructTrain/SelectivityAsymRm/scripts/') and r['archive_commit']==oldchild];assert len(retired)==3
 mapping=out/'revision-map.json';mapping.write_bytes(raw(source,root,'Docs/StructTrain/TimeLearner/History/RootRevisionMap-2026-10-30.json'))
 args=['python3','-m','Scripts.StructTrain.TimeLearner','history','verify-migration',root,'--root',str(source),'--bin-repository',str(source/'Bin'),'--pulselib-repository',str(source/'Libraries/Nmsdk-PulseLib'),'--map',str(mapping),'--output',str(out/'positive.json')]
 p=subprocess.run(args,cwd=source,capture_output=True,timeout=300);(out/'positive-stdout.log').write_bytes(p.stdout);(out/'positive-stderr.log').write_bytes(p.stderr);assert p.returncode==0,p.stderr.decode()
 positive=json.loads((out/'positive.json').read_text());assert positive['source_records_verified']==245 and not positive['whole_migration_attested'] and not positive['runtime_equivalence_attested']
 expected={r['old_path']:'D' for r in retired}
 for name in ['REPORT.md']:expected['Configs/SpikeSamples/StructTrain/SelectivityAsymRm/'+name]='M'
 changed={line.split('\t',1)[1]:line.split('\t',1)[0] for line in git(source/'Bin','diff','--no-renames','--name-status',oldchild,child).splitlines()};assert changed==expected,(changed,expected)
 preserved_report_bodies=[]
 report='Configs/SpikeSamples/StructTrain/SelectivityAsymRm/REPORT.md'
 href='https://github.com/aicommunity/Nmsdk-Bin/blob/'+oldchild+'/Configs/SpikeSamples/StructTrain/SelectivityAsymRm/scripts/l_train_guard.py'
 assert raw(source/'Bin',oldchild,report).replace(b'`l_train_guard.py`',('[РёСЃС‚РѕСЂРёС‡РµСЃРєРёР№ l_train_guard.py]('+href+')').encode())==raw(source/'Bin',child,report)
 historical='Docs/Audit/TimeLearner-2026-09-26-review/evidence/STRUCTURAL_SYNAPSE_RESISTANCE_HISTORY_2026-10-15.ru.md'
 assert raw(source,before,historical).replace(b'../../../../Bin/Configs/SpikeSamples/StructTrain/SelectivityAsymRm/scripts/l_train_guard.py',href.encode())==raw(source,root,historical)
 preserved_report_bodies=[{'path':report,'only_change':'one immutable historical source link'},{'path':historical,'only_change':'one immutable historical source link'}]
 inventory=json.loads(raw(source,root,'Docs/StructTrain/TimeLearner/FourTreeScriptInventory-20261108.json'))
 ext=set(inventory['recognized_suffixes']);actual=[]
 repositories={'root':(source,before),'Bin':(source/'Bin',oldchild),'PulseLib':(source/'Libraries/Nmsdk-PulseLib','2c3eb8dcc128b75da3d3f1e6801ec2a2e0a0090b'),'Rdk':(source/'Rdk','d6c9df759a3ee20ad42fa0a83841f19385fba60a')}
 for name,(repo,revision) in repositories.items():
  for item in subprocess.check_output(['git','-C',str(repo),'ls-tree','-rz','--full-tree',revision]).split(b'\0'):
   if not item:continue
   metadata,path=item.split(b'\t',1);mode,kind,blob=metadata.decode().split();path=path.decode()
   if kind=='blob' and (Path(path).suffix.lower() in ext or mode=='100755' or Path(path).name=='CMakeLists.txt'):actual.append((name,revision,path,blob,mode))
 expected_inventory=[(r['repository'],r['commit'],r['path'],r['blob_sha1'],r['mode']) for r in inventory['paths']]
 assert len(actual)==803 and sorted(actual)==sorted(expected_inventory)
 write('four-tree-inventory.json',{'paths_verified':len(actual),'by_repository':{n:sum(r[0]==n for r in actual) for n in repositories},'all_from_git_trees':True,'classification_implies_retirement':False,'scope_limitations':inventory['limitations']})
 root_paths=set(git(source,'diff','--name-only',before,root).splitlines());assert root_paths=={'Bin','Docs/StructTrain/TimeLearner/script_migration.json','Docs/StructTrain/TimeLearner/AsymRmAdaptiveGuardRetirement.ru.md','Docs/StructTrain/TimeLearner/FourTreeScriptInventory-20261108.json','Docs/StructTrain/TimeLearner/ScriptMigration.ru.md','Docs/Audit/TimeLearner-2026-09-26-review/evidence/STRUCTURAL_SYNAPSE_RESISTANCE_HISTORY_2026-10-15.ru.md'}
 unchanged={}
 for path in ['Scripts','Tests','App','CMakeLists.txt','Libraries','Rdk']:
  a=git(source,'rev-parse',before+':'+path);b=git(source,'rev-parse',root+':'+path);assert a==b;unchanged[path]=a
 write('scope.json',{'root_base':before,'root_candidate':root,'bin_base':oldchild,'bin_candidate':child,'bin_exact_changes':changed,'root_exact_changes':sorted(root_paths),'all_other_bin_blobs_unchanged':True,'preserved_original_report_bodies':preserved_report_bodies,'unchanged_root_native_and_code_trees':unchanged,'scientific_verdict':None})
 def tree(repo,old,changes):
  entries={}
  for item in (subprocess.check_output(['git','-C',str(repo),'ls-tree','-z',old]).split(b'\0') if old else []):
   if item:
    h,n=item.split(b'\t',1);mode,kind,oid=h.decode().split();entries[n.decode()]=(mode,kind,oid)
  groups={}
  for path,value in changes.items():
   h,sep,tail=path.partition('/')
   if sep:groups.setdefault(h,{})[tail]=value
   else:entries[h]=value
  for name,sub in groups.items():entries[name]=('040000','tree',tree(repo,entries[name][2] if name in entries else None,sub))
  content=b''.join((entries[n][0].lstrip('0')+' '+n).encode()+b'\0'+bytes.fromhex(entries[n][2]) for n in sorted(entries,key=lambda n:n+('/' if entries[n][1]=='tree' else '')))
  return git(repo,'hash-object','-w','-t','tree','--stdin',data=content)
 record=retired[0];path=record['old_path'];mode=git(source/'Bin','ls-tree',oldchild,'--',path).split()[0]
 btree=tree(source/'Bin',git(source/'Bin','rev-parse',child+'^{tree}'),{path:(mode,'blob',record['blob_sha1'])})
 badbin=git(source/'Bin','-c','user.name=TimeLearner Agent','-c','user.email=timelearner@localhost','commit-tree',btree,'-p',child,data=b'Negative restored historical AsymRm driver path\n')
 rtree=tree(source,git(source,'rev-parse',root+'^{tree}'),{'Bin':('160000','commit',badbin)})
 negative=git(source,'-c','user.name=TimeLearner Agent','-c','user.email=timelearner@localhost','commit-tree',rtree,'-p',root,data=b'Negative root points at restored historical AsymRm driver\n')
 args[5]=negative;args[-1]=str(out/'negative-must-not-exist.json');p=subprocess.run(args,cwd=source,capture_output=True,timeout=300);(out/'negative-stdout.log').write_bytes(p.stdout);(out/'negative-stderr.log').write_bytes(p.stderr)
 assert p.returncode==2 and ('migration_old_path_still_present:'+path).encode() in p.stderr and not (out/'negative-must-not-exist.json').exists()
 for name,repo,tip,exclude in [('root',source,negative,root),('bin',source/'Bin',badbin,child)]:
  with (out/('negative-'+name+'.pack')).open('wb') as f:subprocess.run(['git','-C',str(repo),'pack-objects','--revs','--stdout'],input=(tip+'\n^'+exclude+'\n').encode(),stdout=f,check=True)
 write('negative.json',{'root_commit':negative,'bin_commit':badbin,'restored_path':path,'returncode':p.returncode,'expected_reason':'migration_old_path_still_present:'+path,'output_receipt_absent':True,'old_script_materialized_or_executed':False})
 write('source-hashes.json',{p.relative_to(source).as_posix():sha(p) for p in (source/'Scripts/StructTrain/TimeLearner').rglob('*.py')})
 registry.validate_paths(token);assert not errors;passed=True
except BaseException as error:write('exception.json',{'reason':str(error),'traceback':traceback.format_exc()})
finally:
 stop.set()
 if thread:thread.join(timeout=30)
 write('terminal.json',{'checks_passed':passed,'records_verified':245 if passed else None,'native_models_executed':0,'old_scripts_executed':False,'whole_migration_complete':False,'scientific_verdict':None})
 print('CLOSED',passed,flush=True)

from pathlib import Path
import json,os,datetime,subprocess,re,urllib.parse,posixpath
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner';p=D/'FinalScientificProgress-20261204.json';v=json.loads(p.read_bytes());v['status_current_20261205']=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),closed_native_cold_conditions=10,full_cold_histories_accepted=9,last_cold_failure='Classic/Ns/Fast3 timeout, incomplete_loaded_files;434 DATA4 probes declared, no completed full history.',closed_actual_frozen_Test_models=9,last_ClassicNsFast3=dict(source_revision='3bc6410557f2a39247aa6b9ae32ff69cd28807549ac36e2f88a23e5eea4af546',recognition_revision='268fe82ddc3896f0e043428dc4bc3a9ea49997340d0b9ff80d5b1b4b421856c0',actual_confirmation_counts=dict(TP=1,FP=2,FN=0,TN=5),actual_confirmation_target_lag_seconds=.002,frozen_Test_pending=True,source='FinalClassicNsFast3InterruptedExport-20261205.json'),stage9_accepted='Stage09Accepted-20261205.json',Windows20k_original_source_archive='Windows8TwentyKRetainedSourceArchive-20261205.json',whole_plan_complete=False);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf8')
# Validate the actual new metadata and local documentation destinations, using Git trees for sparse children.
changes=subprocess.check_output(['git','-C',str(R),'diff','--name-only','HEAD'],text=True).splitlines();untracked=subprocess.check_output(['git','-C',str(R),'ls-files','--others','--exclude-standard'],text=True).splitlines();names=sorted(set(changes+untracked));links=0
for n in names:
 p=R/n
 if p.suffix=='.json'and p.is_file():json.loads(p.read_bytes())
 if p.suffix=='.md'and p.is_file():
  for m in re.finditer(r'!?\[[^\]\n]*\]\(([^)\n]+)\)',p.read_text('utf-8-sig')):
   value=urllib.parse.unquote(m[1].strip().strip('<>').split(' "',1)[0].split('#',1)[0])
   if not value or re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:',value)or value.startswith('//'):continue
   target=posixpath.normpath(posixpath.join(posixpath.dirname(n),value));links+=1
   if (R/target).exists():continue
   child=None
   for prefix,repo,rev in [('Libraries/Nmsdk-PulseLib/','E:/Science-Repo/pulselib-capacitance-acceptance','025652b1fbe94094edd2a44328c46ed02aeac9b9'),('Bin/','E:/Science-Repo/nmsdk-bin-integrate-20261205','74d1ca746fe2606e4b54b2b9ef873db0cd3d7b93'),('Rdk/','E:/Science-Repo/rdk-class-image-portability','33e9b664306b49ad93d2fd7886c249f1026407fa')]:
    if target.startswith(prefix):child=(repo,rev+':'+target[len(prefix):]);break
   assert child and subprocess.run(['git','-C',child[0],'cat-file','-e',child[1]],capture_output=True,env={**os.environ,'GIT_NO_LAZY_FETCH':'1'}).returncode==0,(n,value)
print(json.dumps(dict(metadata_files_checked=len(names),new_document_relative_links_checked=links)))

from pathlib import Path
import os,sys,json,subprocess,hashlib,time
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
W=T/'tl-Win8-20k-readonly-recovery-20261205-r1';r=json.loads((W/'transfer-receipt.json').read_bytes());files={name:W/name for name in r['files']};assert len(files)==501
for name,item in r['files'].items():
 raw=files[name].read_bytes();assert len(raw)==item['bytes']and hashlib.sha256(raw).hexdigest()==item['sha256']
C=W/'source-controls';q=json.loads((C/'request.json').read_bytes());assert q['frequency_hz']==20000
for name,sha in q['assets'].items():assert hashlib.sha256((C/name).read_bytes()).hexdigest()==sha,name
original=T/'classic-rs-quarter20k-group18000-cold-win8-20261202-controls';head=subprocess.check_output(['git','-C',str(original),'rev-parse','HEAD'],text=True).strip();assert head=='62c848544d6568bd3ad6847663932e2d572d5a01'
bundle=W/'original-controls.bundle';assert not bundle.exists();subprocess.run(['git','-C',str(original),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True,timeout=60)
files['recovery/transfer-receipt.json']=W/'transfer-receipt.json';files['Git-controls/original-controls.bundle']=bundle
started=time.monotonic();v=create_native_bundle(files,W/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True)
records={}
for name in ('bundle.json','primary.tar.xz'):
 p=W/'primary'/name;records[name]=dict(path=str(p),size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
report=dict(kind='timelearner_Win8_20k_all_retained_source_portable_byte_bundle',schema_version=1,members=len(v['members']),expanded_bytes=v['expanded_bytes'],objects=records,source_control_commit=head,original_source_files=501,original_windows_compute_calls=0,new_Train=False,source_assets_all_verified=True,local_cache_is_transient=True,external_primary_publication_complete=False,compression_wall_seconds=time.monotonic()-started)
(W/'prepared-primary.json').write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps(report))

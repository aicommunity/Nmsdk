from pathlib import Path
import os,subprocess,time,json,shutil,hashlib
T=Path(os.environ['TEMP']);W=T/'tl-Win8-20k-readonly-recovery-20261205-r1';assert not W.exists();W.mkdir()
job='classic-rs-quarter20k-group18000-cold-win8-20261202';remote='D:/Projects/TimeLearnerWorker';commands=['get -R "'+remote+'/jobs/'+job+'" "'+(W/'source-job').as_posix()+'"','get -R "'+remote+'/controls/'+job+'" "'+(W/'source-controls').as_posix()+'"']
batch=W/'read-only.sftp';batch.write_text('\n'.join(commands)+'\n','utf8');start=time.monotonic()
with (W/'sftp-stdout.log').open('xb') as out,(W/'sftp-stderr.log').open('xb') as err:
 p=subprocess.Popen(['sftp','-q','-oBatchMode=yes','-oConnectTimeout=8','-R','16','-B','262144','-J','user@10.245.1.12','-b',str(batch),'user@10.245.1.8'],stdout=out,stderr=err)
 (W/'transfer-owner.json').write_text(json.dumps(dict(pid=p.pid,source=remote,job=job,read_only=True,maximum_new_local_bytes=2*1024**3,maximum_wall_seconds=900,Windows_model_or_audit_calls=0),indent=2),'utf8')
 while p.poll() is None:
  size=sum(x.stat().st_size for x in W.rglob('*')if x.is_file());assert size<=2*1024**3 and shutil.disk_usage(W).free>=32*1024**3
  if time.monotonic()-start>900:p.terminate();raise TimeoutError('bounded read-only SFTP transfer')
  time.sleep(2)
 assert p.returncode==0,(W/'sftp-stderr.log').read_text('utf8')[-3000:]
 files={}
 for label in ('source-job','source-controls'):
  for x in (W/label).rglob('*'):
   assert not x.is_symlink()
   if x.is_file():files[x.relative_to(W).as_posix()]=dict(bytes=x.stat().st_size,sha256=hashlib.sha256(x.read_bytes()).hexdigest())
 receipt=dict(kind='timelearner_Windows8_retained_20k_source_read_only_SFTP_recovery',schema_version=1,source_job=job,source_server='10.245.1.8',source_base=remote,files=files,members=len(files),expanded_bytes=sum(x['bytes']for x in files.values()),wall_seconds=time.monotonic()-start,new_Windows_compute_or_model_calls=0,source_files_changed=False,original_execution_outcome_unchanged=True,external_primary_publication_complete=False)
 (W/'transfer-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n','utf8');print(json.dumps({k:v for k,v in receipt.items()if k!='files'}))

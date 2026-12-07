from pathlib import Path
import json,os,sys,ast,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
s='''from pathlib import Path
import json,subprocess,hashlib,shutil
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/publication-LT-67050207245b-20261201';C=B/'requests/classic-ns-tau-cquarter-cadence32-worker4-20261201';commit=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip();raw=subprocess.check_output(['git','-C',str(C),'pack-objects','--revs','--stdout'],input=(commit+'\\n').encode());marker=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive/archive.root.json').read_bytes()
print(json.dumps(dict(bootstrap_commit=subprocess.check_output(['git','-C',str(A),'rev-parse','HEAD'],text=True).strip(),source_control_pack_bytes=len(raw),source_control_pack_sha256=hashlib.sha256(raw).hexdigest(),archive_marker_sha256=hashlib.sha256(marker).hexdigest(),local_free_bytes=shutil.disk_usage(B).free,data_free_bytes=shutil.disk_usage('/mnt/disk2tb/Nmsdk-StructTrainExpData').free)))
'''
witness=remote('Worker4-cadence32-archive-final-preflight','4',s,timeout=45);(T/'tl-Worker4-cadence32-archive-final-preflight-20261202.json').write_text(json.dumps(witness,indent=2)+'\n','utf8')
D=T/'Worker4-ClassicNs-cadence32-primary-Data2-20261202-controls';q=json.loads((D/'request.json').read_bytes());q['bootstrap_commit']=witness['bootstrap_commit'];q['preparation_maximum_bytes']=64*1024**2
assert witness['archive_marker_sha256']==q['archive_marker_sha256'] and witness['source_control_pack_bytes']<=q['maximum_control_pack_bytes']
p=D/'worker.py';text=p.read_text('utf8');lines=text.splitlines();lines=[" with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False)"if line.lstrip().startswith("with Path(p).open('x',encoding='utf8')as f:json.dump")else line for line in lines];text='\n'.join(lines)+'\n';ast.parse(text,feature_version=(3,10));p.write_text(text,'utf8')
q['worker_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('4',q['base'],q['job_id'],D,memory=q['memory_bytes'],wall=100000,transport_timeout=160,cpu_quota_percent=100);v=dict(request=q,launch=launch,preflight=witness);(T/'tl-Worker4-Ns32-primary-archive-dispatch-20261202.json').write_text(json.dumps(v,indent=2)+'\n','utf8');print(json.dumps(dict(job_id=q['job_id'],launch=launch,expected_contract_tests=30,source_control_pack_bytes=witness['source_control_pack_bytes'],new_Native_calls=0)))

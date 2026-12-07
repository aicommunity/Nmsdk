from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,sys,subprocess
B=Path('/home/user/Nmsdk-experiments');J='Worker4-ClassicNs-cadence32-primary-Data2-20261202';U='timelearner-'+J+'.service';r=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show',U,'-p','MainPID','-p','InvocationID'],text=True).splitlines());assert r['MainPID']=='308854'and r['InvocationID']=='14550244fe1c4277b70038514061bb0a';proc=Path('/proc/308854');fields=(proc/'stat').read_text().rsplit(') ',1)[1].split();assert fields[19]=='321560112'
A=B/'operators/cadence32-archive-7817e37324aa-20261202';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
P=B/'readbacks'/(J+'-prepare');out=write_json_record(P/'owner.json',dict(pid=308854,start_ticks=fields[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit='timelearner-'+J,executable=str((proc/'exe').resolve(strict=True)),role='closed_primary_archive',recorded_by='administrative_live_handle_readback',native_experiment=False),output_root=P)
print(json.dumps(dict(owner_record=out,source_or_runtime_modified=False,actual_unit=r)))
'''
r=remote('Worker4-archive-owned-activity-readback','4',s,timeout=45);(T/'tl-Worker4-archive-owned-activity-readback-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))

from tl_data4_ops_20261206 import *
import time,uuid,argparse

CENTRAL=r'''
from pathlib import Path
import sys,json,time,threading,traceback,shutil
cfg=CONFIG
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206';O=Path(cfg['control']);AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive')
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner import external_archive as archive
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
size=sum(r['bytes']for r in cfg['grant']['items']);budget=max(256*1024**2,2*size+128*1024**2)
assert shutil.disk_usage(AR).free>=8*1024**3+budget
deadline=time.monotonic()+1800
while True:
 try:
  lease=reg.reserve('Data4-publish-'+cfg['grant']['grant_id'],[dict(path=str(O),access='write'),dict(path=str(AR),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=budget))
  break
 except ReservationError as e:
  if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise
  time.sleep(5)
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start();foreign_closed=False
try:
 G=AR/'operations/Data4Consolidation-20261206'/cfg['grant']['grant_id'];G.mkdir(parents=True,exist_ok=False)
 write_json_record(G/'grant.json',cfg['grant'],output_root=G)
 write_json_record(O/'ready.json',dict(grant_path=str(G/'grant.json'),reservation_token=lease['token'],grant=cfg['grant']),output_root=O)
 while not(O/'foreign-writer-closure.json').is_file():time.sleep(2)
 closure=json.loads((O/'foreign-writer-closure.json').read_bytes())
 assert closure['kind']=='Data4_foreign_source_writer_kernel_closure' and closure['grant_id']==cfg['grant']['grant_id'] and closure['source_host']==cfg['grant']['source_host']
 assert closure['observation']['all_processes_closed']is True and closure['source_reservations_released']is True
 foreign_closed=True
 ack=json.loads((G/'acknowledgement.json').read_bytes())
 assert ack['grant_id']==cfg['grant']['grant_id'] and ack['all_destinations_verified']is True and ack['source_host']==cfg['grant']['source_host']
 expected={r['relative_path']:(r['sha256'],r['bytes'])for r in cfg['grant']['items']}
 assert len(ack['objects'])==len(expected)
 for row in ack['objects']:
  ref=row['reference'];assert(ref['sha256'],ref['bytes'])==expected.pop(row['relative_path'])
  archive.resolve(ref,AR)
 assert not expected
 result=dict(kind='Data4_archive_batch_closed_and_verified',schema_version=1,grant_id=cfg['grant']['grant_id'],source_host=cfg['grant']['source_host'],source_root=cfg['grant']['source_root'],source_objects=ack['objects'],foreign_writer_closure=closure,all_destinations_verified=True,source_files_deleted=0)
 write_json_record(O/'result.json',result,output_root=O)
 ref=archive.store(O/'result.json',AR)
 write_json_record(O/'catalogue-reference.json',ref,output_root=O)
 print(json.dumps(dict(completed=True,objects=len(ack['objects']),bytes=size,catalogue=ref)),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),foreign_closed=foreign_closed),output_root=O);raise
finally:
 stop.set();t.join(15)
 if foreign_closed:reg.release(lease['token'],note='Source writer kernel group closed on original host; destination objects verified or failure retained')
'''

PUBLISHER=r'''
from pathlib import Path
import sys,json,threading,traceback
cfg=CONFIG;B=Path(cfg['base']);A=B/'maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206';O=Path(cfg['output']);S=Path(cfg['source_root'])
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.archive_batch_publication import publish
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=reg.reserve('Data4-source-'+cfg['grant_id'],[dict(path=str(O),access='write'),dict(path=str(S),access='read'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=64*1024**2))
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 result=publish(cfg['grant_path'],cfg['archive_root'],S,O/'publication',source_host=cfg['source_host'])
 write_json_record(O/'completed.json',dict(completed=True,grant_id=cfg['grant_id'],objects=len(result['objects'])),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc()),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='LAN archive publication worker finished; source paths unchanged')
'''

def run(h,source,items):
    gid=str(uuid.uuid4());co=BASE[17]+'/maintenance/Data4Consolidation-20261206-a1/LAN-publications/'+gid
    po=BASE[h]+'/maintenance/Data4Consolidation-20261206-a1/LAN-publications/'+gid
    if po==source or po.startswith(source.rstrip('/')+'/'):
        po=BASE[h]+'/maintenance/Data4Consolidation-20261206-source-publications-a1/'+gid
    grant=dict(kind='nmsdk_Data4_publication_grant',schema_version=2,archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',grant_id=gid,source_host=str(h),source_root=source,expires_unix=time.time()+3600,requires_foreign_writer_closure=True,maximum_source_bytes=sum(x['bytes']for x in items),items=items)
    assert 0<grant['maximum_source_bytes']<=8*1024**3
    cfg=dict(control=co,grant=grant)
    central=launch(17,BASE[17]+'/maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206',co,'CONFIG='+repr(cfg)+'\n'+CENTRAL,'Data4-central-publication-grant',memory=1024**3,wall=7200)
    save('tl-Data4-batch-'+gid+'-central.json',central)
    for i in range(1200):
        z=remote(17,"from pathlib import Path;import json;p=Path("+repr(co)+");print(json.dumps(dict(ready=(p/'ready.json').is_file(),failure=(p/'failure.json').read_text()if(p/'failure.json').exists()else None)))")
        if z['failure']:raise RuntimeError(z['failure'])
        if z['ready']:break
        time.sleep(2)
    else:raise RuntimeError('central_grant_not_ready')
    cfg=dict(base=BASE[h],output=po,source_root=source,source_host=str(h),grant_id=gid,archive_root='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',grant_path='/mnt/disk4tb/Nmsdk-StructTrainExpArchive/operations/Data4Consolidation-20261206/'+gid+'/grant.json')
    source_binding=launch(h,BASE[h]+'/maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206',po,'CONFIG='+repr(cfg)+'\n'+PUBLISHER,'Data4-LAN-source-publisher',memory=1024**3,wall=3600)
    save('tl-Data4-batch-'+gid+'-source.json',source_binding)
    code='''from pathlib import Path
import sys,json
B=Path(BASE);A=B/'maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206';O=Path(OUTPUT);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
x=inspect(O/'contained');r=Reservations.read_snapshot(B/'resource-reservations.sqlite3')
print(json.dumps(dict(observation=x,source_reservations_released=not any(z['state']=='held'and z['job_id']==JOB for z in r['leases']),failure=(O/'failure.json').read_text()if(O/'failure.json').exists()else None)))
'''
    for k,v in [('BASE',BASE[h]),('OUTPUT',po),('JOB','Data4-source-'+gid)]:code=code.replace(k,repr(v))
    while True:
        z=remote(h,code)
        if z['observation']['all_processes_closed']:
            assert z['source_reservations_released'],z
            closure=dict(kind='Data4_foreign_source_writer_kernel_closure',grant_id=gid,source_host=str(h),**z)
            save('tl-Data4-batch-'+gid+'-foreign-closure.json',closure)
            s="from pathlib import Path;import json,sys;A=Path('/media/user/Data/TimeLearnerRefactor/maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206');sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record;O=Path("+repr(co)+");write_json_record(O/'foreign-writer-closure.json',"+repr(closure)+",output_root=O);print(json.dumps({'recorded':True}))"
            remote(17,s);break
        print(json.dumps(dict(grant_id=gid,host=h,state='source_writer_running')),flush=True);time.sleep(10)
    while True:
        s="from pathlib import Path;import json;O=Path("+repr(co)+");print(json.dumps(dict(result=json.loads((O/'result.json').read_bytes())if(O/'result.json').exists()else None,failure=(O/'failure.json').read_text()if(O/'failure.json').exists()else None,catalogue=json.loads((O/'catalogue-reference.json').read_bytes())if(O/'catalogue-reference.json').exists()else None)))"
        z=remote(17,s)
        if z['failure']:raise RuntimeError(z['failure'])
        if z['catalogue']:
            save('tl-Data4-batch-'+gid+'-result.json',z)
            print(json.dumps(dict(grant_id=gid,host=h,completed=True,objects=len(items),bytes=grant['maximum_source_bytes'],catalogue=z['catalogue'])),flush=True);return z
        time.sleep(3)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('host',type=int);parser.add_argument('source');args=parser.parse_args()
    code='''from pathlib import Path
import json,hashlib
root=Path(SOURCE).absolute();rows=[]
for p in sorted(root.rglob('*')):
 if p.is_file():
  assert not p.is_symlink() and p.resolve()==p
  h=hashlib.sha256()
  with p.open('rb')as f:
   for b in iter(lambda:f.read(1024**2),b''):h.update(b)
  rows.append(dict(relative_path=p.relative_to(root).as_posix(),sha256=h.hexdigest(),bytes=p.stat().st_size))
print(json.dumps(dict(source_root=str(root),items=rows)))
'''.replace('SOURCE',repr(args.source))
    z=remote(args.host,code,timeout=300);run(args.host,z['source_root'],z['items'])

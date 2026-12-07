import ast
from pathlib import Path
p=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Scripts/StructTrain/TimeLearner/matched_scientific_primary.py');s=p.read_text('utf8')
def change(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
change('main=disk=lease=dl=thread=None;','main=disk=lease=dl=thread=None;archive_disk=archive_lease=None;')
change("if dl:disk.heartbeat(dl['token'],ttl_seconds=1200)","if dl:disk.heartbeat(dl['token'],ttl_seconds=1200)\n     if archive_lease:archive_disk.heartbeat(archive_lease['token'],ttl_seconds=1200)")
change("req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'cold_primary_worker_changed');", "req(AR.stat().st_dev==B.stat().st_dev or q.get('archive_registry'),'matched_primary_separate_archive_volume_requires_reservation');req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'cold_primary_worker_changed');")
change("(AR,'write')","(AR,'read'if q.get('archive_registry')else'write')")
change("demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=32*1024**2)","demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=(32 if q.get('archive_registry')else 40)*1024**2)")
a="write('reservations.json',dict(main=lease,shared=dl));";b="""\n     if q.get('archive_registry'):
      archive_disk=Reservations.open_existing(q['archive_registry']);archive_lease=archive_disk.reserve(q['job_id'],[dict(path=str(AR),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=8*1024**2))
     write('reservations.json',dict(main=lease,shared=dl,archive=archive_lease));""";change(a,b)
change("write('catalogue.json',cat);ref=store(O/'catalogue.json',AR);", "write('catalogue.json',cat);req((O/'catalogue.json').stat().st_size<=1024**2,'matched_primary_catalogue_byte_bound');ref=store(O/'catalogue.json',AR);")
change("if dl:disk.release(dl['token'],note='Cold physical gate complete primary ended; source retained')", "if archive_lease:archive_disk.release(archive_lease['token'],note='Matched primary catalogue publication ended')\n     if dl:disk.release(dl['token'],note='Cold physical gate complete primary ended; source retained')")
ast.parse(s,feature_version=(3,10));p.write_text(s,'utf8');print('Separate catalogue-volume reservation added; original runtime/source data unchanged.')


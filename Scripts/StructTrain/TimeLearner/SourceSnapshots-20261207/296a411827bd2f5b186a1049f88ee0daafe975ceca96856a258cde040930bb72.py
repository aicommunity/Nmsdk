from pathlib import Path
import os,sys,json,ast,hashlib,shutil
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
old=T/'Elder-inhibition-ClassicNs-Both-complete-recognition-primary-20261203-r2-controls';job='Elder-inhibition-ClassicNs-Both-complete-recognition-primary-20261203-r3';D=T/(job+'-controls');D.mkdir();w=(old/'worker.py').read_text('utf8')
replacements={
 'p=d=l=dl=None;':'p=d=arc_pool=l=dl=al=None;',
 "(AR,'read')":"(AR,'write')",
 "d=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3')":"d=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');arc_pool=Reservations.open_existing(B/'resource-reservations-archive-publication.sqlite3')",
 "if dl:d.heartbeat(dl['token'],ttl_seconds=1200)":"if dl:d.heartbeat(dl['token'],ttl_seconds=1200)\n if al:arc_pool.heartbeat(al['token'],ttl_seconds=1200)",
 "write('reservations.json',dict(main=l,shared=dl))":"al=arc_pool.reserve(q['job_id'],[dict(path=str(AR/'objects'),access='write'),dict(path=str(AR/'experiments/2026-12-03'),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=1024**2));write('reservations.json',dict(main=l,shared=dl,archive_index_volume=al))",
 "if dl:d.release(dl['token'],note='Closed recognition composite publication ended; original sources retained')":"if al:arc_pool.release(al['token'],note='Closed recognition archive index publication ended; at most1MiB')\n if dl:d.release(dl['token'],note='Closed recognition composite publication ended; original sources retained')",
}
for before,after in replacements.items():assert w.count(before)==1,(before,w.count(before));w=w.replace(before,after)
insert=r'''
def receiver_manifest(row):
 from pathlib import PurePosixPath
 from Scripts.StructTrain.TimeLearner.archive_retirement import _link
 R=Path(row['receiver']);regular=dict(row['files']);links={};policy=[]
 for name,origin in row['links'].items():
  relative=PurePosixPath(name);text=origin['link_text'];req(relative.name in ALIASES and PurePosixPath(text).name==text and text not in ('','.','..'),'closed_recognition_glog_alias_contract')
  target=(relative.parent/text).as_posix();req(target in row['files'],'closed_recognition_glog_target_not_in_origin_inventory');path=R/name
  if path.is_symlink():
   record=_link(path);req(record['link_text']==text,'closed_recognition_link_text_changed');links[name]=record;representation='actual_receiver_link'
  else:
   req(path.is_file(),'closed_recognition_alias_missing');actual=file_record(path);expected=row['files'][target];req(actual['size']==expected['bytes']and actual['sha256']==expected['sha256'],'closed_recognition_regular_glog_alias_bytes_differ');regular[name]=expected;representation='SMB_regular_alias_checked_against_original_target'
  policy.append(dict(alias=name,target=target,representation=representation,origin_link_record_preserved=True,original_files_changed=False))
 declarations=[dict(root=str(R),relative_path=n,expected_bytes=v['bytes'],expected_sha256=v['sha256'])for n,v in regular.items()]
 return R,declarations,links,policy
'''
needle='try:\n req(file_record(C/\'worker.py\')';assert w.count(needle)==1;w=w.replace(needle,insert+'\n'+needle)
before="files={};readbacks=[]";assert w.count(before)==1;w=w.replace(before,"files={};readbacks=[];receiver_manifests=[];alias_policies=[]")
before="declarations=[dict(root=str(R),relative_path=n,expected_bytes=v['bytes'],expected_sha256=v['sha256'])for n,v in row['files'].items()];verify_closed_namespace(R,declarations,row['links']);readbacks.append"
after="R,declarations,receiver_links,policy=receiver_manifest(row);verify_closed_namespace(R,declarations,receiver_links);receiver_manifests.append((R,declarations,receiver_links));alias_policies.append(dict(label=label,aliases=policy));readbacks.append"
assert w.count(before)==1;w=w.replace(before,after)
before="sourcecat=resolve(q['source_Train_primary'],AR,data_root=DATA)";assert w.count(before)==1;w=w.replace(before,"write('alias-policy.json',dict(policy='retain-regular-glog-aliases-v1',roots=alias_policies,origin_link_provenance_not_reconstructed=True));files['producer/alias-policy.json']=O/'alias-policy.json'\n "+before)
before="for label,row in proof['roots'].items():\n  R=Path(row['receiver']);verify_closed_namespace(R,[dict(root=str(R),relative_path=n,expected_bytes=v['bytes'],expected_sha256=v['sha256'])for n,v in row['files'].items()],row['links']);guard()"
after="for R,declarations,receiver_links in receiver_manifests:\n  verify_closed_namespace(R,declarations,receiver_links);guard()"
assert w.count(before)==1;w=w.replace(before,after);ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w.encode());shutil.copyfile(old/'source-controls.pack',D/'source-controls.pack')
q=json.loads((old/'request.json').read_bytes());q.update(job_id=job,unit='tl-'+job,worker_sha256=hashlib.sha256(w.encode()).hexdigest(),preserved_collection_refusal='r2: M40 glog links appear as regular files through SMB; refused before archive. r3 uses explicit existing retain-regular-glog-aliases-v1 policy with exact origin target byte verification, receiver namespace before/after, archive index write reservation. No source or Native repeated.');(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
r=control_dispatch('11',q['base'],job,D,memory=2*1024**3,wall=7800);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))

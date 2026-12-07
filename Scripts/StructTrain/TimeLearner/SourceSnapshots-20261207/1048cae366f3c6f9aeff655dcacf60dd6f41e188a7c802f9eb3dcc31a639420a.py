from pathlib import Path
import os,sys,json,subprocess,hashlib,copy
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R));from Scripts.StructTrain.TimeLearner.history import resolve_revision
p=R/'Docs/StructTrain/TimeLearner/script_migration.json';original=p.read_bytes();v=json.loads(original);changes=[];cache={};env={**os.environ,'GIT_NO_LAZY_FETCH':'1'}
for record in v['retired_files']+v.get('moved_files',[]):
 if record['repository']!='root':continue
 old=record['archive_commit'];cache.setdefault(old,resolve_revision(R,old)['resolved_revision']);new=cache[old]
 if old==new:continue
 assert subprocess.run(['git','-C',str(R),'merge-base','--is-ancestor',new,'f95a0daef25a2622c18a01e1f08d21bbfc8a0ef8'],capture_output=True,env=env,timeout=20).returncode==0,(old,new)
 raw=subprocess.check_output(['git','-C',str(R),'show',new+':'+record['old_path']],env=env,timeout=30);assert len(raw)==record['bytes']and hashlib.sha256(raw).hexdigest()==record['content_sha256']
 before={k:copy.deepcopy(record.get(k))for k in ('archive_url','retrieval_command','retrieval_revision')};url=record.get('archive_url');assert url and '/blob/'+old+'/' in url
 record['archive_url']=url.replace('/blob/'+old+'/', '/blob/'+new+'/');record['retrieval_revision']=new;record['retrieval_command']=['git','show',new+':'+record['old_path']]
 changes.append(dict(repository='root',old_path=record['old_path'],original_archive_commit=old,resolved_retrieval_revision=new,before=before,after={k:record[k]for k in ('archive_url','retrieval_command','retrieval_revision')},exact_source_bytes_verified=True,published_accepted_ancestry_verified=True))
assert v['complete']is False
p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf8')
proof=dict(kind='timelearner_root_script_retrieval_metadata_after_history_cleanup',schema_version=1,original_manifest_sha256=hashlib.sha256(original).hexdigest(),updated_manifest_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),records_total=len(v['retired_files'])+len(v.get('moved_files',[])),updated_records=len(changes),changes=changes,original_archive_commits_unchanged=True,source_blobs_or_content_digests_changed=False,manifest_complete=False,new_numerical_execution=False,whole_stage9_accepted=False)
(R/'Docs/StructTrain/TimeLearner/ScriptRetrievalRevisionRefresh-20261205.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps(dict(records=proof['records_total'],retrieval_records_refreshed=len(changes),aliases=len(cache))))

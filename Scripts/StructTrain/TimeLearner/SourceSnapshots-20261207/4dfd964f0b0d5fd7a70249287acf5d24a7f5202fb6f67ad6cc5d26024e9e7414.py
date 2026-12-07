from pathlib import Path
import os,json,subprocess,re,hashlib,collections,sys
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');BR=Path('E:/Science-Repo/nmsdk-bin-integrate-20261205');v=json.loads((T/'tl-retired-script-Markdown-links-20261205.json').read_bytes());rows=v['links_to_retired_paths'];manifest=json.loads((R/'Docs/StructTrain/TimeLearner/script_migration.json').read_bytes());records={(x['repository'],x['old_path']):x for x in manifest['retired_files']+manifest.get('moved_files',[])};repos={'root':R,'Bin':BR};env={**os.environ,'GIT_NO_LAZY_FETCH':'1'};verified={}
sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.history import resolve_revision
for row in rows:
 key=(row['target_repository'],row['retired_path']);record=records[key]
 if key not in verified:
  repo=repos[key[0]];original_sha=record['archive_commit'];sha=resolve_revision(R,original_sha)['resolved_revision']if key[0]=='root'else original_sha
  attempt=subprocess.run(['git','-C',str(repo),'show',sha+':'+key[1]],env=env,capture_output=True)
  if attempt.returncode and key[0]=='Bin':
   raw=subprocess.check_output(['git','-C',str(R/'Bin'),'cat-file','blob',record['blob_sha1']],env=env)
   assert len(raw)==record['bytes']and hashlib.sha256(raw).hexdigest()==record['content_sha256']
   imported=subprocess.check_output(['git','-C',str(repo),'hash-object','-w','--stdin'],input=raw,env=env).decode().strip();assert imported==record['blob_sha1']
   attempt=subprocess.run(['git','-C',str(repo),'show',sha+':'+key[1]],env=env,capture_output=True)
  assert attempt.returncode==0,attempt.stderr.decode(errors='replace');raw=attempt.stdout
  assert len(raw)==record['bytes']and hashlib.sha256(raw).hexdigest()==record['content_sha256']
  latest='f95a0daef25a2622c18a01e1f08d21bbfc8a0ef8'if key[0]=='root'else'caee178328f5ed934c961093de2a28e10cc9b326'
  assert subprocess.run(['git','-C',str(repo),'merge-base','--is-ancestor',sha,latest],env=env,capture_output=True).returncode==0,('archive_commit_not_reachable',sha)
  verified[key]=dict(repository=key[0],path=key[1],original_archive_commit=original_sha,resolved_archive_commit=sha,blob_sha1=record['blob_sha1'],content_sha256=record['content_sha256'],reachable_from_accepted_branch=True)
groups=collections.defaultdict(list)
for row in rows:groups[(row['document_repository'],row['document_path'])].append(row)
changes=[]
for (role,name),entries in groups.items():
 p=repos[role]/name;assert p.is_file(),str(p);existing=p.read_bytes();original=subprocess.check_output(['git','-C',str(repos[role]),'show',v['roots'][role]+':'+name],env=env);text=original.decode('utf8');replacements={}
 for row in entries:
  old=row['matched_text'];url=row['archive_url'];assert url and '/blob/'+row['archive_commit']+'/' in url
  resolved=verified[(row['target_repository'],row['retired_path'])]['resolved_archive_commit'];url=url.replace('/blob/'+row['archive_commit']+'/', '/blob/'+resolved+'/');row['resolved_archive_url']=url
  match=re.fullmatch(r'(!?\[[^\]\n]*\])\(([^)\n]+)\)',old);assert match
  replacements[old]=match[1]+'('+url+')'
 count=0
 for old,new in replacements.items():
  n=text.count(old);assert n>0;count+=n;text=text.replace(old,new)
 assert count==len(entries),(name,count,len(entries))
 newline='\r\n'if'\r\n'in text else'\n'
 notice='> Исторический документ. Архивные ссылки служат для извлечения удалённых файлов.'+newline+'> Версия исходного опыта и его выводы сохраняются в описании ниже.'+newline+newline
 if not text.startswith(notice):text=notice+text
 target=text.encode('utf8');assert existing.replace(b'\r\n',b'\n')in (original.replace(b'\r\n',b'\n'),target.replace(b'\r\n',b'\n')),('unexpected_document_edit',role,name)
 if b'\r\n'in existing:target=target.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
 p.write_bytes(target);changes.append(dict(repository=role,path=name,links_repaired=count,before_Git_blob_sha256=hashlib.sha256(original).hexdigest(),after_checkout_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),scientific_values_or_conclusions_changed=False))
proof=dict(kind='timelearner_historical_inline_links_repaired_to_exact_reachable_Git_sources',schema_version=1,source_scan_roots=v['roots'],scanned_markdown_files=v['Markdown_files'],repaired_links=len(rows),changed_documents=changes,source_blobs_verified=list(verified.values()),source_links=rows,scope=v['scope'],source_scripts_restored=False,new_numerical_execution=False,whole_stage9_accepted=False,whole_plan_complete=False)
(R/'Docs/StructTrain/TimeLearner/HistoricalScriptLinkRepair-20261205.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps(dict(repaired_links=len(rows),changed_documents=len(changes),verified_sources=len(verified),by_repository=dict(collections.Counter(r['repository']for r in changes)))))

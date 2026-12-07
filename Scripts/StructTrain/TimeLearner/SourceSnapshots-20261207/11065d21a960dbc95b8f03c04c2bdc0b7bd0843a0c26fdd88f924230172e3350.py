from pathlib import Path
import os,json,subprocess,re,posixpath,urllib.parse,hashlib
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');T=Path(os.environ['TEMP']);manifest=json.loads((R/'Docs/StructTrain/TimeLearner/script_migration.json').read_bytes());records=manifest['retired_files']+manifest.get('moved_files',[])
repos={'root':(R,'f95a0daef25a2622c18a01e1f08d21bbfc8a0ef8'),'Bin':(Path('E:/Science-Repo/nmsdk-bin-integrate-20261205'),'74d1ca746fe2606e4b54b2b9ef873db0cd3d7b93'),'PulseLib':(Path('E:/Science-Repo/pulselib-capacitance-acceptance'),'025652b1fbe94094edd2a44328c46ed02aeac9b9'),'Rdk':(Path('E:/Science-Repo/rdk-class-image-portability'),'33e9b664306b49ad93d2fd7886c249f1026407fa')}
retired={(r['repository'],r['old_path']):r for r in records};results=[];counts={};unreadable=[];env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'}
for role,(repo,rev) in repos.items():
 raw=subprocess.check_output(['git','-C',str(repo),'ls-tree','-r','--full-tree',rev],env=env)
 files=[]
 for line in raw.decode('utf8').splitlines():
  meta,path=line.split('\t',1);mode,kind,oid=meta.split()
  if kind=='blob'and path.lower().endswith(('.md','.markdown')):files.append((path,oid))
 p=subprocess.run(['git','-C',str(repo),'cat-file','--batch'],input=''.join(oid+'\n'for _,oid in files).encode(),capture_output=True,env=env,timeout=60);assert p.returncode==0,p.stderr[-1000:]
 data=p.stdout;offset=0;counts[role]=len(files)
 for path,oid in files:
  end=data.index(b'\n',offset);header=data[offset:end].decode();offset=end+1
  if header.endswith(' missing'):unreadable.append(dict(repository=role,path=path,blob=oid));continue
  fields=header.split();assert fields[0]==oid and fields[1]=='blob';size=int(fields[2]);body=data[offset:offset+size];offset+=size+1
  text=body.decode('utf-8-sig',errors='replace')
  if role=='root'and (repo/path).is_file():text=(repo/path).read_text('utf-8-sig',errors='replace')
  patterns=[r'!?\[[^\]\n]*\]\(([^)\n]+)\)',r'(?m)^ {0,3}\[[^\]\n]+\]:\s*(\S+)',r'''\bhref\s*=\s*["']([^"'\n]+)["']''']
  for match in [m for pattern in patterns for m in re.finditer(pattern,text)]:
   dest=match[1].strip().strip('<>');url=urllib.parse.unquote(dest.split(' "',1)[0].split('#',1)[0]);target_role=role
   if not url or re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:',url)or url.startswith('//'):continue
   target=posixpath.normpath(posixpath.join(posixpath.dirname(path),url))
   if role=='root':
    if target.startswith('Bin/'):target_role='Bin';target=target[4:]
    elif target.startswith('Libraries/Nmsdk-PulseLib/'):target_role='PulseLib';target=target[len('Libraries/Nmsdk-PulseLib/'):]
    elif target.startswith('Rdk/'):target_role='Rdk';target=target[4:]
   key=(target_role,target)
   if key in retired:
    record=retired[key];results.append(dict(document_repository=role,document_revision=rev,document_path=path,line=text.count('\n',0,match.start())+1,matched_text=match[0],target_repository=target_role,retired_path=target,archive_commit=record['archive_commit'],archive_url=record.get('archive_url'),retrieval_command=record.get('retrieval_command')))
report=dict(kind='timelearner_read_only_tracked_Markdown_links_to_retired_scripts',schema_version=1,roots={k:v[1]for k,v in repos.items()},Markdown_files=counts,retirement_records=len(records),links_to_retired_paths=results,unreadable=unreadable,scope='Inline/reference Markdown and HTML href relative destinations; no code execution or claim about dynamic callers, code blocks, untracked user files or historical external URLs.',new_numerical_execution=False,whole_stage9_accepted=False)
(T/'tl-retired-script-Markdown-links-after-20261205.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps(dict(files=counts,retired_links=len(results),unreadable=len(unreadable),links=[dict(repo=v['document_repository'],file=v['document_path'],line=v['line'],old=v['retired_path'])for v in results]),ensure_ascii=False)[:7000])


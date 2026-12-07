from pathlib import Path
import hashlib,json,os,subprocess,tempfile
AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');B=Path('/home/user/Nmsdk');closure={'root': {'head': '4e82bc644b9e8447c5714e8c76cb145710ef7848', 'status': ''}, 'Bin': {'recorded_gitlink': '402867ffcf2b9d6fc145bbe5e16f016e15269054', 'head': '402867ffcf2b9d6fc145bbe5e16f016e15269054', 'status': ''}, 'Libraries/Nmsdk-MotionControlLib': {'recorded_gitlink': '85e4494e8596b0998feebff7da2f8d421a6df66f', 'head': '85e4494e8596b0998feebff7da2f8d421a6df66f', 'status': ''}, 'Libraries/Nmsdk-PulseLib': {'recorded_gitlink': '0d001c5cd3d658bd96c6d49efc3bcda8d4fcfdb8', 'head': '0d001c5cd3d658bd96c6d49efc3bcda8d4fcfdb8', 'status': ''}, 'Libraries/Rdk-BasicLib': {'recorded_gitlink': '2927cad5a7456b301217b7abb228f12c9a359ea9', 'head': '2927cad5a7456b301217b7abb228f12c9a359ea9', 'status': ''}, 'Libraries/Rdk-CvBasicLib': {'recorded_gitlink': 'c471297811367abd348c6258bdaeaf8e1a40c7bd', 'head': 'c471297811367abd348c6258bdaeaf8e1a40c7bd', 'status': ''}, 'Libraries/Rdk-HardwareLib': {'recorded_gitlink': 'de40b008e990105856726e01230dde19f42a90a9', 'head': 'de40b008e990105856726e01230dde19f42a90a9', 'status': ''}, 'Rdk': {'recorded_gitlink': '33e9b664306b49ad93d2fd7886c249f1026407fa', 'head': '33e9b664306b49ad93d2fd7886c249f1026407fa', 'status': ''}}
cp=AR/'experiments/2026-11-30/Jump12-BranchRs-COn-COff-cold-full-primary-20261130.json';raw=cp.read_bytes();cat=json.loads(raw);br=(AR/cat['bundle']['object']).read_bytes();assert hashlib.sha256(br).hexdigest()==cat['bundle']['sha256'];bundle=json.loads(br)
env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0','GIT_NO_REPLACE_OBJECTS':'1'}
physical={n.removeprefix('source-2/'):dict(member=n,record=r)for n,r in bundle['members'].items()if n.startswith('source-2/')};groups={k:[]for k in closure};untracked=[];expected=[];repo_results=[]
children=sorted((k for k in closure if k!='root'),key=len,reverse=True)
for name,row in physical.items():
 role=next((k for k in children if name.startswith(k+'/')),'root');local=name if role=='root'else name[len(role)+1:];groups[role].append((name,local,row))
for role,items in groups.items():
 repo=B if role=='root'else B/role;head=closure[role]['head'];p=subprocess.run(['git','-C',str(repo),'ls-tree','-r','-z',head],capture_output=True,env=env)
 if p.returncode:repo_results.append(dict(repository=role,source_commit=head,available=False,error=p.stderr.decode(errors='replace')[-600:]));continue
 tree={}
 for entry in p.stdout.split(b'\0'):
  if not entry:continue
  meta,name=entry.split(b'\t',1);mode,kind,oid=meta.decode().split();tree[name.decode()]=dict(mode=mode,kind=kind,oid=oid)
 selected=[]
 for name,local,row in items:
  e=tree.get(local)
  if e and e['kind']=='blob':selected.append((name,local,row,e))
  else:untracked.append(dict(repository=role,path=name,member=row['member'],record=row['record'],code_like=Path(name).suffix.lower()in('.cpp','.h','.hpp','.c','.cc','.cxx','.hh','.cmake')or Path(name).name=='CMakeLists.txt'))
 with tempfile.TemporaryFile()as errors:
  proc=subprocess.Popen(['git','-C',str(repo),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=errors,env=env)
  try:
   for name,local,row,e in selected:
    proc.stdin.write((e['oid']+'\n').encode());proc.stdin.flush();h=proc.stdout.readline().split();assert len(h)==3 and h[1]==b'blob',(role,local,h)
    size=int(h[2]);assert size<=64*1024**2;body=proc.stdout.read(size);assert len(body)==size and proc.stdout.read(1)==b'\n'
    sha=hashlib.sha256(body).hexdigest();assert hashlib.sha1(b'blob '+str(size).encode()+b'\0'+body).hexdigest()==e['oid']
    expected.append(dict(repository=role,source_commit=head,path=name,member=row['member'],git_blob_sha1=e['oid'],git_mode=e['mode'],bytes=size,sha256=sha,archive_record=row['record'],archive_matches_git_record=row['record']==dict(bytes=size,sha256=sha)))
  finally:
   proc.stdin.close();proc.stdout.close();code=proc.wait();assert code==0,(role,code)
 repo_results.append(dict(repository=role,source_commit=head,available=True,materialized_files=len(items),matched_tracked_files=len(selected)))
print(json.dumps(dict(source_catalogue=dict(path=str(cp),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),source_bundle=cat['bundle'],source_primary=cat['primary'],physical_materialized_files=len(physical),repositories=repo_results,records=expected,untracked_materialized_files=untracked,all_compared_archive_records_match_git=all(r['archive_matches_git_record']for r in expected),all_repositories_available=all(r['available']for r in repo_results),new_Native_calls=0)))

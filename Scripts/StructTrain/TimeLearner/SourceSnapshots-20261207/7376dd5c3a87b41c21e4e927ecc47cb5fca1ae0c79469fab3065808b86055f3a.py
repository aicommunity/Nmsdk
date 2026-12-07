from pathlib import Path
import os,subprocess,json,hashlib,importlib.util
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');P=Path('E:/Science-Repo/pulselib-export-memory');D=T/'Jump12-observer-sdk-pair-20261202-controls';assert not D.exists();D.mkdir()
def git(repo,*args,raw=None,env=None):
 r=subprocess.run(['git','-C',str(repo),*args],input=raw,capture_output=True,env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0',**(env or{})})
 if r.returncode:raise RuntimeError('git:'+args[0]+':'+r.stderr.decode(errors='replace')[-1600:])
 return r.stdout
parent=git(R,'rev-parse','HEAD').decode().strip();original=json.loads((T/'tl-observer-baseline-functional-inputs-20261202.json').read_bytes())
pulse_candidate=git(P,'rev-parse','HEAD').decode().strip();assert pulse_candidate=='d7b723a42353f0f2b206948b74ab950ecff6429f'
def make_root(name,parent,pulse):
 idx=T/(name+'-index');assert not idx.exists();env=dict(GIT_INDEX_FILE=str(idx));git(R,'read-tree',parent,env=env)
 for path,sha in [('Bin',original['source_closure']['Bin']['head']),('Libraries/Nmsdk-PulseLib',pulse)]:git(R,'update-index','--cacheinfo','160000,'+sha+','+path,env=env)
 tree=git(R,'write-tree',env=env).decode().strip();commit=git(R,'-c','commit.gpgsign=false','commit-tree',tree,'-p',parent,raw=('Declare '+name+' as an isolated observer A/B SDK; fixed historical resource snapshot, not an integration branch.\n').encode()).decode().strip()
 git(R,'update-ref','--create-reflog','refs/heads/codex/'+name,commit,'0'*40);return commit
baseline=make_root('timelearner-observer-cost-baseline-20261202',parent,'0d001c5cd3d658bd96c6d49efc3bcda8d4fcfdb8')
candidate=make_root('timelearner-observer-cost-candidate-20261202',baseline,pulse_candidate)
assert git(R,'diff','--name-only',baseline,candidate).decode().splitlines()==['Libraries/Nmsdk-PulseLib']
oldroot=json.loads((T/'Jump12-observer-profiles-sdk-20261130-controls/root-projection.json').read_bytes());oldpacket=json.loads((T/'tl-observer-pair-packet-inputs-20261202.json').read_bytes())
def projection(repo,commit,prefixes,stem):
 raw=git(repo,'ls-tree','-r','-t','-z',commit);trees=[];files=[]
 for row in raw.split(b'\0'):
  if not row:continue
  meta,name=row.split(b'\t',1);mode,kind,sha=meta.decode().split();name=name.decode()
  if kind=='tree':trees.append(sha)
  if kind=='blob'and any(name.startswith(p)if p.endswith('/')else name==p for p in prefixes):files.append((name,mode,sha))
 assert files
 names=[sha for _,_,sha in files];data=git(repo,'cat-file','--batch',raw=('\n'.join(names)+'\n').encode());pos=0;inventory={}
 for name,mode,sha in files:
  end=data.index(b'\n',pos);header=data[pos:end].decode().split();assert header[0]==sha and header[1]=='blob';size=int(header[2]);pos=end+1;body=data[pos:pos+size];assert data[pos+size:pos+size+1]==b'\n';pos+=size+1
  inventory[name]=dict(mode=mode,blob_sha1=sha,bytes=size,sha256=hashlib.sha256(body).hexdigest())
 assert pos==len(data)
 ids=list(dict.fromkeys([commit,git(repo,'rev-parse',commit+'^{tree}').decode().strip(),*trees,*names]));packet=git(repo,'pack-objects','--stdout',raw=('\n'.join(ids)+'\n').encode());packname=stem+'.pack';(D/packname).write_bytes(packet)
 v=dict(kind='timelearner_git_source_projection',schema_version=1,commit=commit,shallow_root=True,prefixes=prefixes,inventory=inventory,selected_files=len(files),pack=dict(path=packname,bytes=len(packet),sha256=hashlib.sha256(packet).hexdigest()))
 (D/(stem+'.json')).write_text(json.dumps(v,indent=2)+'\n','utf8');return v
roots={label:projection(R,rev,oldroot['prefixes'],label+'-root')for label,rev in [('baseline',baseline),('candidate',candidate)]}
pc=projection(P,pulse_candidate,oldpacket['pulse_projection']['prefixes'],'candidate-pulse')
# Check exact Git projection restoration with network/lazy fetch disabled.
restorefile=T/'Jump12-observer-profiles-sdk-20261130-controls/git_source_restore.py';(D/'git_source_restore.py').write_bytes(restorefile.read_bytes())
spec=importlib.util.spec_from_file_location('observer_packet_restore',restorefile);restore=importlib.util.module_from_spec(spec);spec.loader.exec_module(restore)
receipts=[]
for stem,v in [('baseline-root',roots['baseline']),('candidate-root',roots['candidate']),('candidate-pulse',pc)]:
 receiver=T/('observer-source-receiver-'+stem+'-20261202');assert not receiver.exists();receipts.append(dict(name=stem,receipt=restore.restore_repository(receiver,v,D)))
q=dict(root_parent=parent,baseline_root=baseline,candidate_root=candidate,candidate_PulseLib=pulse_candidate,source_root_diff_only=['Libraries/Nmsdk-PulseLib'],retained_Bin_snapshot=original['source_closure']['Bin']['head'],branches_are_experimental_SDK_snapshots_not_integration_targets=True,local_offline_restore_receipts=receipts,old_packet_source=oldpacket)
(D/'preparation.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
print(json.dumps(dict(directory=str(D),baseline=baseline,candidate=candidate,pulse=pulse_candidate,offline_receivers=len(receipts),packet_bytes=sum(p.stat().st_size for p in D.glob('*.pack')))))

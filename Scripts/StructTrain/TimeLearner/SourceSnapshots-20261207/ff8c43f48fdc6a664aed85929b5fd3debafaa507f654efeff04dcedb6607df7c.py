from pathlib import Path
import os,subprocess,hashlib,json,ast
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
def git(*args,**kwargs):return subprocess.check_output(['git','-C',str(R),*args],stderr=subprocess.STDOUT,**kwargs)
commit=git('rev-parse','HEAD').decode().strip();assert commit.startswith('4188fa774');rows=git('ls-tree','-r','-t','-z',commit).split(b'\0');objects={commit};blobs=[]
for raw in rows:
 if not raw:continue
 head,name=raw.split(b'\t',1);mode,kind,oid=head.decode().split();name=name.decode('utf8')
 if kind=='tree' or kind=='blob'and(name.startswith('Scripts/')or'/'not in name):objects.add(oid)
 if kind=='blob'and(name.startswith('Scripts/')or'/'not in name):blobs.append((name,oid))
objects.add(git('rev-parse',commit+'^{tree}').decode().strip());pack=git('pack-objects','--stdout',input=('\n'.join(sorted(objects))+'\n').encode());path=T/('TimeLearner-report-cache-Python-'+commit[:12]+'-20261201.pack');assert not path.exists();path.write_bytes(pack);bare=T/('TimeLearner-report-cache-'+commit[:12]+'-offline.git');assert not bare.exists();subprocess.run(['git','init','--bare','-q',str(bare)],check=True,capture_output=True);subprocess.run(['git','--git-dir',str(bare),'index-pack','--stdin'],input=pack,check=True,capture_output=True);count=0
for name,oid in blobs:
 raw=subprocess.check_output(['git','--git-dir',str(bare),'cat-file','blob',oid]);assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==oid
 if name.endswith('.py'):ast.parse(raw,feature_version=(3,10));count+=1
proof=dict(commit=commit,pack=str(path),pack_bytes=len(pack),pack_sha256=hashlib.sha256(pack).hexdigest(),selected_blobs=len(blobs),all_trees_and_root_commit_included=True,offline_selected_blobs_verified=True,Python_ASTs=count,Native_code_changed=False);(T/('TimeLearner-report-cache-source-pack-proof-'+commit[:12]+'-20261201.json')).write_text(json.dumps(proof,indent=2)+'\n','utf8');print(json.dumps(proof,indent=2))

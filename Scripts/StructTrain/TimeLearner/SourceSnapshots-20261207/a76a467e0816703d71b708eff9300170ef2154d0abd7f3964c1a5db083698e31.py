from pathlib import Path
import os,sys,json,base64,subprocess,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');B=Path('E:/Science-Repo/nmsdk-bin-integrate-20261205')
allrows=json.loads((R/'Docs/StructTrain/TimeLearner/HistoricalCampaignProtocolRegistry-20261205.json').read_bytes())['sources']
rows=[r for r in allrows.values()if r['repository']=='Bin']
q=dict(rows=rows,repo='/home/user/tl-agent/Nmsdk/Bin',maximum_pack_bytes=16*1024**2)
script=r'''
from pathlib import Path
import subprocess,os,json,base64,hashlib
q=PAYLOAD
env={**os.environ,'GIT_OPTIONAL_LOCKS':'0','GIT_NO_LAZY_FETCH':'1','GIT_TERMINAL_PROMPT':'0'}
def git(*a,input=None):return subprocess.check_output(['git','-C',q['repo'],*a],input=input,env=env,stderr=subprocess.PIPE,timeout=35)
objects=set();verified=[]
head=git('rev-parse','HEAD').decode().strip()
for r in q['rows']:
 commit=r['snapshot_commit'];raw=git('show',commit+':'+r['path'])
 assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256']
 assert git('rev-parse',commit+':'+r['path']).decode().strip()==r['blob_sha1']
 objects.update([commit,git('rev-parse',commit+'^{tree}').decode().strip()])
 for line in git('ls-tree','-r','-t',commit,'--',r['path']).decode().splitlines():objects.add(line.split('\t',1)[0].split()[2])
 verified.append(dict(commit=commit,path=r['path'],blob=r['blob_sha1'],sha256=r['sha256'],bytes=len(raw)))
 raw=git('pack-objects','--no-reuse-delta','--stdout',input=('\n'.join(sorted(objects))+'\n').encode());assert len(raw)<=q['maximum_pack_bytes']
 assert git('rev-parse','HEAD').decode().strip()==head
 print(json.dumps(dict(pack=base64.b64encode(raw).decode(),pack_sha256=hashlib.sha256(raw).hexdigest(),pack_bytes=len(raw),selected_objects=len(objects),verified=verified,remote_HEAD_unchanged=head)))
'''.replace('PAYLOAD',repr(q))
# Keep normal Python delimiters in the one explicitly declared worker source.
script=script.replace("'\\\\t'","'\\t'").replace("'\\\\n'","'\\n'")
ast.parse(script)
(T/'tl-fill-historical-Bin-source-worker-20261205.py').write_text(script,'utf8')
result=remote('historical-Bin-selected-source-pack-20261205','17',script,timeout=65)
raw=base64.b64decode(result.pop('pack'),validate=True);assert hashlib.sha256(raw).hexdigest()==result['pack_sha256']
before=subprocess.check_output(['git','-C',str(B),'rev-parse','HEAD']);index=Path(subprocess.check_output(['git','-C',str(B),'rev-parse','--git-path','index'],text=True).strip());index=index if index.is_absolute()else B/index;old_index=hashlib.sha256(index.read_bytes()).hexdigest()
subprocess.run(['git','-C',str(B),'index-pack','--stdin'],input=raw,check=True,capture_output=True)
assert subprocess.check_output(['git','-C',str(B),'rev-parse','HEAD'])==before and hashlib.sha256(index.read_bytes()).hexdigest()==old_index
result.update(local_HEAD_unchanged=before.decode().strip(),local_index_unchanged=True,Git_refs_or_worktree_changed=False,new_Native_calls=0)
(T/'tl-historical-Bin-selected-source-pack-receipt-20261205.json').write_text(json.dumps(result,indent=2),'utf8')
print(json.dumps(dict(pack_bytes=len(raw),selected_objects=result['selected_objects'],verified_source_files=len(result['verified']),local_HEAD_unchanged=True)))

from pathlib import Path
import os,sys,json,subprocess,hashlib,ast
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');B=Path('E:/Science-Repo/nmsdk-bin-integrate-20261205');P=Path('E:/Science-Repo/pulselib-capacitance-acceptance')
oldC=T/'Worker4-migration467-production-cli-20261205-r1-controls'
job='Worker4-migration467-final-production-cli-20261205-r1';C=T/(job+'-controls');assert not C.exists();C.mkdir()
def git(repo,*args,**kwargs):return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.PIPE,**kwargs)
def dump(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n','utf8')
root,binary,pulse=[git(p,'rev-parse','HEAD').decode().strip() for p in (R,B,P)]
assert root.startswith('8541953c19') and binary=='74d1ca746fe2606e4b54b2b9ef873db0cd3d7b93'
decl=json.loads((oldC/'declaration.json').read_bytes())
remote_previous='/home/user/Nmsdk-experiments/requests/Worker4-migration467-production-cli-20261205-r1'
for spec in decl['packets'].values():
 for row in spec['packets']:
  if not Path(row['path']).is_absolute() and not row['path'].startswith('/'):row['path']=remote_previous+'/'+row['path']
manifest=json.loads(git(R,'show',root+':Docs/StructTrain/TimeLearner/script_migration.json'))
records=manifest['retired_files']+manifest['moved_files'];assert len(records)==467 and len(manifest['retired_files'])==460 and len(manifest['moved_files'])==7
newrows=json.loads((T/'tl-final4-analyzer-migration-records-20261205.json').read_bytes())
last=next(x for x in records if x['repository']=='Bin' and x['old_path']=='Configs/SpikeSamples/StructTrain/scripts/selectivity_metrics.py')
empty_tree=git(B,'hash-object','-t','tree','-w','--stdin',input=b'').decode().strip()
def edit_tree(repo,tree,parts,mode,kind,oid,created):
 rows={}
 for raw in git(repo,'ls-tree','-z',tree).split(b'\0'):
  if raw:
   meta,name=raw.split(b'\t',1);rows[name]=meta
 name=parts[0].encode()
 if len(parts)>1:
  prior=rows.get(name);child=prior.decode().split()[2] if prior else empty_tree
  child=edit_tree(repo,child,parts[1:],mode,kind,oid,created);rows[name]=('040000 tree '+child).encode()
 else:rows[name]=(mode+' '+kind+' '+oid).encode()
 raw=b''.join(meta+b'\t'+name+b'\0' for name,meta in rows.items());sha=git(repo,'mktree','-z','--missing',input=raw).decode().strip();created.add(sha);return sha
def commit(repo,parent,tree,label):
 raw=('tree '+tree+'\nparent '+parent+'\nauthor TimeLearner Fixture <timelearner@local> 1796428800 +0000\ncommitter TimeLearner Fixture <timelearner@local> 1796428800 +0000\n\n'+label+'\n').encode()
 return git(repo,'hash-object','-t','commit','-w','--stdin',input=raw).decode().strip(),raw
be=set();bt=edit_tree(B,git(B,'rev-parse',binary+'^{tree}').decode().strip(),last['old_path'].split('/'),'100644','blob',last['blob_sha1'],be)
nb,nbraw=commit(B,binary,bt,'Fixture467: restore exactly the retired CSV path');be.update((nb,last['blob_sha1']))
re=set();rt=edit_tree(R,git(R,'rev-parse',root+'^{tree}').decode().strip(),['Bin'],'160000','commit',nb,re)
nr,nrraw=commit(R,root,rt,'Fixture467: bind single restored Bin path');re.add(nr)
(C/'negative-root.tree').write_bytes(git(R,'cat-file','tree',rt));(C/'negative-root.commit').write_bytes(nrraw)
def packet(repo,name,revisions,extra):
 objects=set(extra)
 for revision,blobs in revisions:
  objects.update((revision,git(repo,'rev-parse',revision+'^{tree}').decode().strip()))
  for row in git(repo,'ls-tree','-r','-t','-z',revision).split(b'\0'):
   if row:
    meta,path=row.split(b'\t',1);mode,kind,sha=meta.decode().split()
    if kind=='tree':objects.add(sha)
  objects.update(git(repo,'rev-parse',revision+':'+p).decode().strip() for p in blobs)
 raw=git(repo,'pack-objects','--no-reuse-delta','--stdout','--threads=1',input=('\n'.join(sorted(objects))+'\n').encode())
 name=name+'-467-final-metadata.pack';(C/name).write_bytes(raw);return dict(path=name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),objects=len(objects),history_reachability_walk=False,heavy_result_or_binary_blobs_included=False)
packets={'root':packet(R,'root',[(root,['Docs/StructTrain/TimeLearner/script_migration.json']),('adf4fa7a9f14d59b1a223b45dab825690ece449f',[x['old_path'] for x in newrows])],re),
 'Bin':packet(B,'Bin',[(binary,[])],be),'PulseLib':packet(P,'PulseLib',[(pulse,[])],set())}
for name,row in packets.items():
 decl['packets'][name]['packets'].append({k:row[k] for k in ('path','bytes','sha256')});decl['packets'][name]['target']={'root':root,'Bin':binary,'PulseLib':pulse}[name]
decl.update(expected_manifest_blob_sha1=git(R,'rev-parse',root+':Docs/StructTrain/TimeLearner/script_migration.json').decode().strip(),expected_moved_records=7,expected_retired_records=460,expected_source_records=467,target_root=root,last_blob_sha1=last['blob_sha1'],last_retired_path=last['old_path'],last_retired_repository='Bin',negative_commit_sha1=nr,negative_tree_sha1=rt,restored_path_negative_revision=nr,source_record_set_sha256=hashlib.sha256(json.dumps(records,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(),new_negative_Bin_commit=nb,new_metadata_packets=packets,reused467_control=remote_previous)
decl['expected_manifest_complete']=True
dump(C/'declaration.json',decl);(C/'revision-map.json').write_bytes((oldC/'revision-map.json').read_bytes())
sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
projection=build_projection(R,root,['Scripts/StructTrain/TimeLearner/','Scripts/StructTrain/Classifier/','AGENTS.md','.gitignore','.gitattributes','.gitmodules'],C/'operator.pack');projection['pack']['path']='operator.pack';dump(C/'projection.json',projection)
worker=(oldC/'worker.py').read_text('utf8')
changes={"dict(path=q['reused463_controls'],access='read'),":"dict(path=q['reused463_controls'],access='read'),dict(path=q['reused467_controls'],access='read'),",
 "or packet_path.resolve().is_relative_to(Path(q['reused463_controls']).resolve())":"or packet_path.resolve().is_relative_to(Path(q['reused463_controls']).resolve())or packet_path.resolve().is_relative_to(Path(q['reused467_controls']).resolve())"}
for before,after in changes.items():assert worker.count(before)==1;worker=worker.replace(before,after)
ast.parse(worker,feature_version=(3,10));(C/'worker.py').write_bytes(worker.encode());(C/'test_runner.py').write_bytes((oldC/'test_runner.py').read_bytes())
oldq=json.loads((oldC/'request.json').read_bytes())
q=dict(oldq,job_id=job,unit='tl-'+job,actor='/home/user/Nmsdk-experiments/operators/migration467-final-cli-'+root[:12]+'-20261205',actor_commit=root,reused467_controls=remote_previous,expected_source_records=467,worker_sha256=hashlib.sha256(worker.encode()).hexdigest(),purpose='Final current-manifest production CLI467 exact bytes/absence and restored CSV negative, explicit complete=True flag and refreshed retrieval metadata. Actual new test/source actor at candidate Root8541953c19; read-only reuse of400+463+467 source packets. No historical scripts, models or science.1536MiB Main/slot,256MiB local output,32GiB floor.')
dump(C/'request.json',q)
dump(T/'tl-migration467-final-prepared-20261205.json',dict(job=job,controls=str(C),target_root=root,Bin=binary,PulseLib=pulse,packets=packets,negative_root=nr,negative_Bin=nb,source_record_set_sha256=decl['source_record_set_sha256'],local_tests_run=False))
print(json.dumps(dict(prepared=job,root=root,records=467,new_metadata_bytes=sum(x['bytes'] for x in packets.values()),local_tests_run=False)))
sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
v=control_dispatch('4',q['base'],job,C,memory=1536*1024**2,wall=2400)
dump(T/(job+'-dispatch.json'),v);print(json.dumps(v))

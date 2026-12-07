from pathlib import Path, PurePosixPath
import ast, hashlib, json, os, subprocess, sys

T=Path(os.environ['TEMP'])
R=Path('E:/Science-Repo/nmsdk-final-script-retirement-20261205')
B=Path('E:/Science-Repo/nmsdk-bin-final-script-retirement-20261205')
P=Path('E:/Science-Repo/pulselib-capacitance-acceptance')
job='Worker4-migration463-production-cli-20261205-r1'
C=T/(job+'-controls');assert not C.exists();C.mkdir()
def git(repo,*args,**kwargs):
    return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.PIPE,**kwargs)
def head(repo):return git(repo,'rev-parse','HEAD').decode().strip()
root,binary,pulse=map(head,(R,B,P))
assert root=='29dd439efdf007be38f73f6e11df1d9416b18418'
assert binary=='4a20778056d520a9b867cace3e70b9da9514dedf'
assert pulse=='025652b1fbe94094edd2a44328c46ed02aeac9b9'
def dump(path,value):path.write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())
old=json.loads((T/'tl-goal-existing400-Git-corpus-contract-20261205.json').read_bytes())
oldC='/home/user/Nmsdk-experiments/requests/Worker4-migration400-production-cli-20261203'
decl=old['declaration.json'];decl['packets']=json.loads(json.dumps(decl['packets']))
for spec in decl['packets'].values():
    for row in spec['packets']:row['path']=oldC+'/'+row['path']
manifest_raw=git(R,'show',root+':Docs/StructTrain/TimeLearner/script_migration.json')
manifest=json.loads(manifest_raw)
records=manifest['retired_files']+manifest['moved_files']
assert len(records)==463 and len(manifest['retired_files'])==456 and len(manifest['moved_files'])==7
newrows=json.loads((T/'tl-final63-script-migration-edits-20261205.json').read_bytes())['records']
last=next(r for r in records if r['repository']=='Bin'and r['old_path']=='Configs/SpikeSamples/StructTrain/scripts/selectivity_metrics.py')

# Create a single restored-path negative entirely as Git objects; no old file
# is checked out. These synthetic test commits do not move any source ref.
empty_tree=git(B,'hash-object','-t','tree','-w','--stdin',input=b'').decode().strip()
def edit_tree(repo,tree,parts,mode,kind,oid,created):
    rows={}
    for raw in git(repo,'ls-tree','-z',tree).split(b'\0'):
        if raw:
            meta,name=raw.split(b'\t',1);rows[name]=meta
    name=parts[0].encode()
    if len(parts)>1:
        previous=rows.get(name)
        child=previous.decode().split()[2]if previous else empty_tree
        child=edit_tree(repo,child,parts[1:],mode,kind,oid,created)
        rows[name]=('040000 tree '+child).encode()
    else:rows[name]=(mode+' '+kind+' '+oid).encode()
    # git mktree applies Git's tree-name sort order.
    raw=b''.join(meta+b'\t'+name+b'\0'for name,meta in rows.items())
    result=git(repo,'mktree','-z','--missing',input=raw).decode().strip();created.add(result);return result
def commit(repo,parent,tree,label):
    raw=('tree '+tree+'\nparent '+parent+'\nauthor TimeLearner Fixture <timelearner@local> 1796428800 +0000\ncommitter TimeLearner Fixture <timelearner@local> 1796428800 +0000\n\n'+label+'\n').encode()
    oid=git(repo,'hash-object','-t','commit','-w','--stdin',input=raw).decode().strip()
    return oid,raw
bin_extra=set()
bin_tree=edit_tree(B,git(B,'rev-parse',binary+'^{tree}').decode().strip(),last['old_path'].split('/'),'100644','blob',last['blob_sha1'],bin_extra)
negative_bin,negative_bin_raw=commit(B,binary,bin_tree,'Fixture: restore only retired CSV entry point')
bin_extra.update((negative_bin,last['blob_sha1']))
root_extra=set()
root_tree=edit_tree(R,git(R,'rev-parse',root+'^{tree}').decode().strip(),['Bin'],'160000','commit',negative_bin,root_extra)
negative_root,negative_root_raw=commit(R,root,root_tree,'Fixture: pin single restored-path Bin negative')
root_extra.add(negative_root)
(C/'negative-root.tree').write_bytes(git(R,'cat-file','tree',root_tree))
(C/'negative-root.commit').write_bytes(negative_root_raw)

def metadata_packet(repo,name,revisions,extra):
    objects=set(extra)
    for revision,blobs in revisions:
        objects.update((revision,git(repo,'rev-parse',revision+'^{tree}').decode().strip()))
        for raw in git(repo,'ls-tree','-r','-t','-z',revision).split(b'\0'):
            if raw:
                meta,path=raw.split(b'\t',1);mode,kind,oid=meta.decode().split()
                if kind=='tree':objects.add(oid)
        for path in blobs:objects.add(git(repo,'rev-parse',revision+':'+path).decode().strip())
    raw=git(repo,'pack-objects','--no-reuse-delta','--stdout','--threads=1',input=('\n'.join(sorted(objects))+'\n').encode())
    path=name+'-463-metadata.pack';(C/path).write_bytes(raw)
    return dict(path=path,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),objects=len(objects),history_reachability_walk=False,heavy_result_or_binary_blobs_included=False)
new_root=[r['old_path']for r in newrows if r['repository']=='root']
new_bin=[r['old_path']for r in newrows if r['repository']=='Bin']
packets={
 'root':metadata_packet(R,'root',[(root,['Docs/StructTrain/TimeLearner/script_migration.json']),('d731b0eadcf7701db59cb32f7649bcafe8fa30d2',new_root)],root_extra),
 'Bin':metadata_packet(B,'Bin',[(binary,[]),('20c044f86286f101f344d3c42b78b6558f105508',new_bin)],bin_extra),
 'PulseLib':metadata_packet(P,'PulseLib',[(pulse,[])],set()),
}
for name,row in packets.items():
    decl['packets'][name]['packets'].append({k:row[k]for k in ('path','bytes','sha256')})
    decl['packets'][name]['target']={'root':root,'Bin':binary,'PulseLib':pulse}[name]
decl.update(expected_manifest_blob_sha1=git(R,'rev-parse',root+':Docs/StructTrain/TimeLearner/script_migration.json').decode().strip(),expected_moved_records=7,expected_retired_records=456,expected_source_records=463,target_root=root,last_blob_sha1=last['blob_sha1'],last_retired_path=last['old_path'],last_retired_repository='Bin',negative_commit_sha1=negative_root,negative_tree_sha1=root_tree,restored_path_negative_revision=negative_root,
 source_record_set_sha256=hashlib.sha256(json.dumps(records,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
 new_negative_Bin_commit=negative_bin,new_metadata_packets=packets,reused400_control=oldC)
dump(C/'declaration.json',decl);dump(C/'revision-map.json',old['revision-map.json'])
sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
projection=build_projection(R,root,['Scripts/StructTrain/TimeLearner/','Scripts/StructTrain/Classifier/','AGENTS.md','.gitignore','.gitattributes','.gitmodules'],C/'operator.pack')
projection['pack']['path']='operator.pack';dump(C/'projection.json',projection)

worker=(T/'tl-migration400-worker.py-20261205').read_text('utf8')
changes={
 "dict(path=str(C),access='read')]":"dict(path=str(C),access='read'),dict(path=q['reused400_controls'],access='read'),dict(path=q['bootstrap_actor'],access='read')]",
 "P=O/'cli/migration-cli-400'":"P=O/'cli'/('migration-cli-'+str(q['expected_source_records']))",
 "len(positive['checks'])==400":"len(positive['checks'])==q['expected_source_records']",
 "source_records_verified=400,retired_records=396,moved_records=4":"source_records_verified=q['expected_source_records'],retired_records=decl['expected_retired_records'],moved_records=decl['expected_moved_records']",
}
for before,after in changes.items():
    assert worker.count(before)==1,(before,worker.count(before));worker=worker.replace(before,after)
oldline=" raw=(C/packet['path']).read_bytes();assert len(raw)==packet['bytes'] and hashlib.sha256(raw).hexdigest()==packet['sha256'];subprocess.run"
newline=" packet_path=C/packet['path'];assert packet_path.resolve().is_relative_to(C.resolve())or packet_path.resolve().is_relative_to(Path(q['reused400_controls']).resolve());raw=packet_path.read_bytes();assert len(raw)==packet['bytes'] and hashlib.sha256(raw).hexdigest()==packet['sha256'];subprocess.run"
assert worker.count(oldline)==1;worker=worker.replace(oldline,newline)
# Verify every reused/new immutable packet again after the real production CLI.
anchor=" write(O/'terminal.json',dict(execution='completed'"
insert=" for description in decl['packets'].values():\n  for packet in description['packets']:\n   raw=(C/packet['path']).read_bytes();assert len(raw)==packet['bytes'] and hashlib.sha256(raw).hexdigest()==packet['sha256'],'source_packet_changed_after_test'\n"
assert worker.count(anchor)==1;worker=worker.replace(anchor,insert+anchor)
ast.parse(worker,feature_version=(3,10));(C/'worker.py').write_bytes(worker.encode())
runner=(T/'tl-migration400-test_runner.py-20261205').read_text('utf8');assert runner.count('source_records_expected=400')==1;runner=runner.replace('source_records_expected=400',"source_records_expected=q['expected_source_records']");ast.parse(runner,feature_version=(3,10));(C/'test_runner.py').write_bytes(runner.encode())
request=dict(kind='timelearner_Git_only_production_migration_CLI_acceptance',schema_version=1,job_id=job,unit='tl-'+job,actor='/home/user/Nmsdk-experiments/operators/migration463-cli-'+root[:12]+'-20261205',actor_commit=root,base='/home/user/Nmsdk-experiments',bootstrap_actor=old['request']['bootstrap_actor'],reused400_controls=oldC,expected_source_records=463,maximum_output_bytes=256*1024**2,maximum_wait_seconds=1800,worker_sha256=hashlib.sha256((C/'worker.py').read_bytes()).hexdigest(),whole_migration_attested=False,purpose='Real production history CLI verifies exact463 source records and absence of old paths; one restored CSV path negative. Read-only reuse of accepted400 Git metadata plus new63 source blobs, no historical code or Native execution. Existing Main1slot/1536MiB/256MiB and32GiB free floor on Worker4.')
dump(C/'request.json',request)
dump(T/'tl-migration463-prepared-20261205.json',dict(job=job,controls=str(C),target_root=root,Bin=binary,PulseLib=pulse,packets=packets,negative_root=negative_root,negative_Bin=negative_bin,projection_files=projection['selected_files'],projection_bytes=projection['pack']['bytes'],local_tests_run=False))
print(json.dumps(dict(job=job,target_root=root,records=463,negative_root=negative_root,negative_Bin=negative_bin,new_metadata_bytes=sum(r['bytes']for r in packets.values()),projection_bytes=projection['pack']['bytes'],local_tests_run=False)))

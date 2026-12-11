"""Export complete immutable SDK trees as eight independent shallow Git packs.

Transport preparation only. Parents are deliberately omitted and declared as
shallow boundaries by the receiving stage; no commit is recreated or relabelled.
No source SDK, model, compiler, Native, reservation or claim is modified.
"""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import traceback

sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer572-source-01')
spec=importlib.util.spec_from_file_location('P8_peer572_support',OWN/'p8_peer_control_support.py')
s=importlib.util.module_from_spec(spec);sys.modules[spec.name]=s;spec.loader.exec_module(s)
MIB,GIB=s.MIB,s.GIB
HEADS={'root':'fd6950fad4623217ed9661ad6aca8c5d676f0c8e',
 'Bin':'e079fc8d44b29ae2434548ba9eafe65a06f2b8a9',
 'Libraries/Nmsdk-PulseLib':'a4ea9b145a6b2c2e69aa45d251c915b26b06f4b4',
 'Rdk':'d59225a760d62de3ebb5843a0355e8130d6d0dc0',
 'Libraries/Nmsdk-MotionControlLib':'85e4494e8596b0998feebff7da2f8d421a6df66f',
 'Libraries/Rdk-BasicLib':'2927cad5a7456b301217b7abb228f12c9a359ea9',
 'Libraries/Rdk-CvBasicLib':'c471297811367abd348c6258bdaeaf8e1a40c7bd',
 'Libraries/Rdk-HardwareLib':'de40b008e990105856726e01230dde19f42a90a9'}
DEST=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-sdk572-snapshot-01')
POLICY=dict(kind='axone_P8_peer572_complete_shallow_SDK_transport',schema_version=1,node='AQUA3060',
 source_root=str(s.SDK),heads=HEADS,target_node='MINIPC',output=str(DEST),
 complete_commit_and_recursive_tree=True,commit_ancestors_included=False,receiver_requires_explicit_shallow_boundary=True,
 maximum_pack_bytes=512*MIB,maximum_total_pack_bytes=2*GIB,maximum_git_metadata_bytes=64*MIB,
 minimum_free_bytes=32*GIB,maximum_output_bytes=32*MIB,
 compiler_allowed=False,models_allowed=False,Native_allowed=False,new_claims_allowed=False,
 original_SDK_mutation_allowed=False,runtime_admitted=False,numerical_equivalence_attested=False,full_P8_accepted=False,
 limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=3600))
ctx=s.PeerControl(572,Path(__file__),POLICY,source_files=4)


def pack(repo,head,target,label):
    listing=DEST/('tree-'+label+'.bin')
    with listing.open('xb') as output:
        done=subprocess.run([str(s.GIT),'-C',str(repo),'ls-tree','-r','-t','-z','--full-tree',head],
            stdout=output,stderr=subprocess.PIPE,timeout=120,creationflags=0x08000000)
    s.need(done.returncode==0 and len(done.stderr)<=MIB and
        listing.stat().st_size<=POLICY['maximum_git_metadata_bytes'],'bounded_complete_tree_inventory')
    raw=listing.read_bytes()
    s.need(len(raw)<=POLICY['maximum_git_metadata_bytes'],'bounded_tree_inventory')
    objects={head,ctx.command('-C',str(repo),'rev-parse',head+'^{tree}').decode().strip()}
    blobs=trees=links=0
    for row in raw.split(b'\0'):
        if not row:continue
        meta,name=row.split(b'\t',1);mode,kind,oid=meta.decode('ascii').split()
        if mode=='160000':s.need(kind=='commit','gitlink_kind');links+=1;continue
        s.need(kind in ('tree','blob') and len(oid)==40,'tree_inventory_type')
        objects.add(oid);blobs+=kind=='blob';trees+=kind=='tree'
    ids=('\n'.join(sorted(objects))+'\n').encode('ascii')
    # Stream packs directly to disk. The outer Job bounds both pack threads
    # and memory; no recursive history traversal or network fetch is requested.
    err=ctx.out/('pack-'+label+'-stderr.log')
    with target.open('xb') as output,err.open('xb') as errors:
        done=subprocess.run([str(s.GIT),'-C',str(repo),'-c','gc.auto=0','-c','maintenance.auto=false',
            'pack-objects','--threads=1','--window-memory=64m','--stdout'],input=ids,
            stdout=output,stderr=errors,timeout=600,creationflags=0x08000000)
    s.need(done.returncode==0 and 0<target.stat().st_size<=POLICY['maximum_pack_bytes'],'complete_bounded_tree_pack')
    pattern=ctx.command('-C',str(repo),'rev-parse','--path-format=absolute','--git-path','info/sparse-checkout').decode().strip()
    sparse=None
    if Path(pattern).exists():
        s.need(0<Path(pattern).stat().st_size<=65536,'bounded_sparse_pattern')
        destination=DEST/('sparse-'+label+'.txt');shutil.copyfile(pattern,destination)
        cone=ctx.command('-C',str(repo),'config','--default','false','--get','core.sparseCheckoutCone').decode().strip()
        s.need(cone in ('true','false'),'explicit_sparse_mode')
        sparse=dict(name=destination.name,cone=cone,**s.record(destination))
    return dict(name=target.name,head=head,pack=s.record(target),commit_is_shallow_boundary=True,
        objects=len(objects),blobs=blobs,trees=trees,gitlinks=links,sparse=sparse)


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,Native_executed=False,
        original_SDK_modified=False,runtime_admitted=False,numerical_equivalence_attested=False,full_P8_accepted=False)
    try:
        own,p=ctx.declaration()
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before=source_closure(s.SDK);s.need({k:v['head'] for k,v in before.items()}==HEADS,'exact_eight_repository_source')
        s.need(not DEST.exists() and shutil.disk_usage(DEST.parent).free>=p['minimum_free_bytes'],'fresh_transport_and_free_space')
        DEST.mkdir();rows=[]
        for n,(part,head) in enumerate(HEADS.items()):
            repo=s.SDK if part=='root' else s.SDK/part
            row=pack(repo,head,DEST/('sdk-'+str(n)+'.pack'),str(n));row['repository_path']='' if part=='root' else part
            rows.append(row)
            s.need(sum(r['pack']['bytes'] for r in rows)<=p['maximum_total_pack_bytes'],'aggregate_pack_budget')
        s.need(source_closure(s.SDK)==before,'unchanged_source_closure')
        manifest=s.save(DEST/'snapshot.json',dict(kind=p['kind'],schema_version=1,complete=True,
            producer_root=own['root_commit'],producer_bin=own['bin_commit'],source_closure=before,repositories=rows,
            commit_ancestors_included=False,receiving_shallow_boundary_required=True,runtime_admitted=False))
        s.need(sum(v.stat().st_size for v in ctx.out.rglob('*') if v.is_file())<=p['maximum_output_bytes'],'audit_output_budget')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            snapshot=manifest,repository_count=len(rows),total_pack_bytes=sum(r['pack']['bytes'] for r in rows),
            immutable_source_closure=before)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;s.save(ctx.out/'verification.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

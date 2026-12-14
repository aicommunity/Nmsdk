"""Materialize exact private shallow SDK trees on MINIPC; metadata only.

Old b80 SDK supplies only short bounded ownership/bootstrap helpers. It is not
an admitted scientific executor. A later stage must qualify fd runtime/numerics.
"""
import importlib.util
import os
from pathlib import Path
import shutil
import sys
import traceback

sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer573-source-01')
spec=importlib.util.spec_from_file_location('P8_peer573_metadata_support',OWN/'p8_minipc_source_control.py')
s=importlib.util.module_from_spec(spec);sys.modules[spec.name]=s;spec.loader.exec_module(s)
MIB,GIB=s.MIB,s.GIB
NEW=Path(r'C:\Projects\nmsdk-axone-sdks\p8-longwall516-01')
OLD_HEADS={'root':'b80d969ba8fdd93227673bb6a48047aa28b70c42',
 'Bin':'341a9295274abf523b6cb009912b87c7aa151e26',
 'Libraries/Nmsdk-PulseLib':'e97098bbb2110162163e4407aaa6f45a433c2467',
 'Rdk':'daaf283632517911c08d8544b871b82e5a751945',
 'Libraries/Nmsdk-MotionControlLib':'85e4494e8596b0998feebff7da2f8d421a6df66f',
 'Libraries/Rdk-BasicLib':'2927cad5a7456b301217b7abb228f12c9a359ea9',
 'Libraries/Rdk-CvBasicLib':'c471297811367abd348c6258bdaeaf8e1a40c7bd',
 'Libraries/Rdk-HardwareLib':'de40b008e990105856726e01230dde19f42a90a9'}
# The published protocol is independently tied to its exact Bin blob by the
# bootstrap helper, including actual closed572 identities and snapshot hash.
POLICY=s.read(OWN/'protocol.json')
ctx=s.PeerControl(573,Path(__file__),POLICY,source_files=4)


def shared_basis():
    errors=[]
    for candidate in (r'Y:\Nmsdk-AxoneTimeLearner-Data',r'\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Data'):
        try:
            root=Path(candidate)
            s.need(s.record(root/'archive.root.json')==POLICY['archive_marker'] and
                s.read(root/'archive.root.json')['archive_id']==POLICY['archive_id'],'identified_15E')
            base=root/'Reviews/p8-sdk572-snapshot-01'
            s.need(s.record(base/'snapshot.json')==POLICY['snapshot'],'exact_closed_snapshot')
            closed=s.read(base/'closed572/owner.json');result=s.read(base/'closed572/result.json')
            proof=s.read(base/'closed572/verification.json')
            s.need(closed==result and s.natural(closed) and closed['job_name']==POLICY['export_owner']['job_name'] and
                closed['process_times']['creation_filetime']==POLICY['export_owner']['creation_filetime'] and
                closed['process_times']['exit_filetime']==POLICY['export_owner']['exit_filetime'] and
                s.record(base/'closed572/verification.json')==POLICY['export_verification'] and
                proof['complete'] is True and proof['models_executed'] is proof['Native_executed'] is False,
                'actual_naturally_closed_export572')
            return root,base,s.read(base/'snapshot.json')
        except Exception:errors.append(dict(candidate=candidate,error=traceback.format_exc()))
    s.save(ctx.out/'shared-access-refusal.json',dict(complete=False,candidates=errors))
    raise ValueError('P8_peer573_qualified_shared_source_unavailable')


def worker():
    state=dict(complete=False,finished=False,models_executed=False,Native_executed=False,compiler_executed=False,
        original_SDK_modified=False,runtime_admitted=False,numerical_equivalence_attested=False,full_P8_accepted=False)
    try:
        own,p=ctx.declaration()
        s.need(p['target']==str(NEW) and p['old_heads']==OLD_HEADS and
            p['limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=3600) and
            p['minimum_start_free_bytes']==70*GIB and p['minimum_remaining_free_bytes']==64*GIB and
            p['maximum_pack_bytes']==512*MIB and p['maximum_total_pack_bytes']==2*GIB and
            p['compiler_allowed'] is p['models_allowed'] is p['Native_allowed'] is p['new_claims_allowed'] is False,
            'exact_metadata_only_limits')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before=source_closure(s.SDK);s.need({k:v['head'] for k,v in before.items()}==OLD_HEADS,'exact_old_eight_repository_context')
        s.need(not NEW.exists() and NEW.parent.resolve()==s.SDK.parent.resolve() and
            shutil.disk_usage(NEW.parent).free>=p['minimum_start_free_bytes'],'fresh_new_SDK_and_free_space')
        root,base,snapshot=shared_basis();rows=snapshot['repositories']
        s.need(snapshot['complete'] is True and snapshot['producer_root']==p['export_root'] and
            snapshot['producer_bin']==p['export_bin'] and snapshot['receiving_shallow_boundary_required'] is True and
            snapshot['commit_ancestors_included'] is False and len(rows)==8 and
            {('root' if not r['repository_path'] else r['repository_path']):r['head'] for r in rows}==p['new_heads'] and
            sum(r['pack']['bytes'] for r in rows)<=p['maximum_total_pack_bytes'],'eight_exact_complete_tree_packs')
        witness=root/'Reviews/p8-sdk573-minipc-access-01';witness.mkdir(exist_ok=False)
        proof=s.save(witness/'write-witness.json',dict(node=ctx.node,archive_id=p['archive_id'],
            producer_root=own['root_commit'],metadata_only=True))
        s.need(s.record(witness/'write-witness.json')=={k:proof[k] for k in ('bytes','sha256')},'actual_User_shared_write_readback')
        NEW.mkdir()
        for n,row in enumerate(rows):
            part=row['repository_path'];target=NEW/part
            s.need((part=='' if n==0 else part in p['new_heads']) and
                target.resolve().is_relative_to(NEW.resolve()) and not target.resolve().is_relative_to(s.SDK.resolve()),'only_new_private_repositories')
            s.need(row['name']=='sdk-'+str(n)+'.pack' and row['commit_is_shallow_boundary'] is True and
                0<row['pack']['bytes']<=p['maximum_pack_bytes'],'finite_declared_pack')
            pack=base/row['name'];s.need(s.record(pack)==row['pack'],'exact_pack_before_import')
            target.mkdir(parents=True,exist_ok=True);s.need(not (target/'.git').exists(),'fresh_private_metadata')
            ctx.command('init','--quiet',str(target));meta=target/'.git'
            for key,value in [('core.autocrlf','false'),('core.longpaths','true'),('gc.auto','0'),('maintenance.auto','false')]:
                ctx.command('-C',str(target),'config',key,value)
            with pack.open('rb') as stream:ctx.command('-C',str(target),'index-pack','--stdin',stdin=stream)
            s.need(s.record(pack)==row['pack'] and not (meta/'objects/info/alternates').exists(),'private_objects_no_alternates')
            # Keep the original commit object and parent references. Shallow
            # metadata explicitly declares the intentional history boundary.
            with (meta/'shallow').open('xb') as stream:stream.write((row['head']+'\n').encode('ascii'))
            ctx.command('-C',str(target),'fsck','--strict','--no-reflogs')
            sparse=row['sparse']
            if sparse is not None:
                s.need(sparse['name']=='sparse-'+str(n)+'.txt' and sparse['cone'] in ('true','false'),'declared_sparse_pattern')
                source=base/sparse['name'];s.need(s.record(source)=={k:sparse[k] for k in ('bytes','sha256')},'exact_sparse_bytes')
                destination=meta/'info/sparse-checkout';destination.write_bytes(source.read_bytes())
                ctx.command('-C',str(target),'config','core.sparseCheckout','true')
                ctx.command('-C',str(target),'config','core.sparseCheckoutCone',sparse['cone'])
            ctx.command('-C',str(target),'-c','submodule.recurse=false','checkout','-q','-f','-B',
                'work/axone_timelearner/516-frozen-longwall-sdk',row['head'])
            s.need(Path(ctx.command('-C',str(target),'rev-parse','--show-toplevel').decode().strip()).resolve()==target.resolve() and
                ctx.command('-C',str(target),'rev-parse','--is-shallow-repository').strip()==b'true' and
                shutil.disk_usage(NEW.parent).free>=p['minimum_remaining_free_bytes'],'actual_private_shallow_checkout_and_disk')
        closure=source_closure(NEW)
        s.need(closure==snapshot['source_closure'] and source_closure(s.SDK)==before,'exact_new_closure_and_unchanged_old_SDK')
        s.need(sum(v.stat().st_size for v in ctx.out.rglob('*') if v.is_file())<=p['maximum_output_bytes'],
            'bounded_technical_output')
        context=s.save(ctx.out/'projection.json',dict(complete=True,source_closure=closure,old_source_closure=before,
            source_root=str(NEW),old_source_root=str(s.SDK),snapshot=s.ref(base/'snapshot.json'),
            shared_write_witness=proof,all_objects_private=True,alternates_created=False,
            exact_original_commit_objects=True,history_shallow=True,full_ancestral_history_claimed=False))
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            projection_root=p['new_heads']['root'],repository_count=8,all_repositories_clean=True,
            already_accepted_projection_commit_imported=True,projection=context,source_root=str(NEW),
            shared_storage_write_verified=True,old_SDK_immutable=True,full_ancestral_history_claimed=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;s.save(ctx.out/'verification.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

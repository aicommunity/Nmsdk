"""Independent opaque-byte/metadata audit of a closed finite Cal gallery batch.

No scientific observations are decoded. Exact PNG identity can reuse an existing
visual review; it cannot establish equality of physical models or raw traces.
"""
import hashlib
from pathlib import Path, PurePosixPath
from .external_archive import resolve
from .native_evidence import load,require


# Superseded after direct reinspection found clipped lower-row axis labels.
# Keep the historical record intact, but never reuse it as positive evidence.
REVOKED_VISUAL_REVIEWS = {
    'f613dfda3d0a50b6bed90e6afa887a4e5df263a206b3550eefc626616dbb9bf9':
        'Classic50 positive-full four-Soma PNG labels clipped; see VisualReviewCorrection-20261211-a1.json',
}


def remaining_queue_errors(errors,prior_stop):
    """Account for one archived coordinator transition, preserving later errors."""
    expected="RuntimeError('Gallery batch stopped before further submission')"
    require(type(errors) is list and prior_stop.get('error')==expected and
        prior_stop.get('native_model_calls')==0 and prior_stop.get('automatic_retry') is False and
        errors[:1]==[expected],'gallery_batch_audit_prior_stop_not_proven')
    return errors[1:]


def build(contexts,declaration,state,review_references,*,require_complete=True,prior_coordinator_stop_reference=None):
    primary=contexts['primary'];replica=contexts['replica'];root=primary.checked();other=replica.checked()
    require(primary.storage_id!=replica.storage_id and primary.archive_id==replica.archive_id and
        primary.study_id==replica.study_id=='dendr-timelearner2','gallery_batch_audit_distinct_storage_identity')
    entries=declaration['entries'];require(0<len(entries)<=80 and len({e['producer_job'] for e in entries})==len(entries),
        'gallery_batch_audit_unique_declared_entries')
    require(set(state['entries'])<={e['producer_job'] for e in entries},'gallery_batch_audit_foreign_queue_entry')
    verified={};catalog={}
    def twice(ref):
        if ref['sha256'] not in verified:
            resolve(ref,primary);resolve(ref,replica);verified[ref['sha256']]=ref
        return resolve(ref,primary) if ref['bytes']<=4*1024**2 else None
    def sidecar(job,label):
        path=Path('runs')/job/(label+'.json.archive.json');raw=(root/path).read_bytes()
        require(raw==(other/path).read_bytes(),'gallery_batch_audit_replica_sidecar_changed')
        ref=load(root/path);p=twice(ref);require(p is not None,'gallery_batch_audit_compact_metadata_required')
        return ref,load(p)
    queue_errors=list(state['errors']);prior_errors=[]
    if prior_coordinator_stop_reference is not None:
        prior=load(twice(prior_coordinator_stop_reference))
        queue_errors=remaining_queue_errors(queue_errors,prior)
        prior_errors=state['errors'][:1]
    for review_ref,publication_job in review_references:
        require(review_ref['sha256'] not in REVOKED_VISUAL_REVIEWS,
            'gallery_batch_audit_visual_review_revoked')
        review=load(twice(review_ref));rows=review.get('PNG_files_reviewed',review.get('files'))
        require(review['total_observations']==17 and len(rows)==85 and (
            review.get('all_observations_reviewed') is True or review.get('all_gallery_PNGs_reviewed') is True or
            review.get('all_PNGs_visually_reviewed') is True),'gallery_batch_audit_complete_review_required')
        _,pub=sidecar(publication_job,'publication');idx=load(twice(pub['references']['bundle/bundle.json']))
        pngs={r['sha256']:r for n,r in idx['members'].items() if n.startswith('figures/') and n.endswith('.png')}
        require({r['sha256'] for r in rows}==set(pngs),'gallery_batch_audit_review_not_bound_to_PNG_inventory')
        for r in rows:
            item=pngs[r['sha256']];require(r.get('bytes',item['bytes'])==item['bytes'],'gallery_batch_audit_review_size_changed')
            catalog[(item['sha256'],item['bytes'])]=dict(review_reference=review_ref,reviewed_PNG=r)
    results=[]
    for entry in entries:
        producer,publisher,retirement=(entry[n] for n in ('producer_job','publisher_job','retirement_job'))
        for job in (producer,publisher,retirement):
            require(0<len(job)<=180 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in job),'gallery_batch_audit_job_identity')
        queue=state['entries'].get(producer,{})
        if not queue.get('completed'):continue
        require(all(queue[m]['state']=='complete' for m in ('plot','publish','dry','execute')),'gallery_batch_audit_queue_phase_not_closed')
        for job,expected_sha,name in ((producer,entry['producer_request_sha256'],'request.json'),
            (publisher,entry['publisher_sha256'],'publisher.py'),(retirement,entry['retirement_request_sha256'],'request.json')):
            p=Path('incoming')/job/name;raw=(root/p).read_bytes()
            require(hashlib.sha256(raw).hexdigest()==expected_sha and raw==(other/p).read_bytes(),'gallery_batch_audit_packet_changed')
        q=load(root/'incoming'/producer/'request.json');rq=load(root/'incoming'/retirement/'request.json')
        require(q['worker_host']=='Worker4' and q['schema_version']==2 and q['source_job_id']==entry['source_Cal'] and
            q['source_phase']==entry['source_phase'] and q['execution_profile']['observations']==17 and
            rq['source_job']==producer and rq['publication_job']==publisher and rq['worker_host']=='Worker4',
            'gallery_batch_audit_source_scope_changed')
        for job,packet in ((producer,q),(retirement,rq)):
            for name,sha in packet['files'].items():
                p=Path('incoming')/job/name;raw=(root/p).read_bytes()
                require(hashlib.sha256(raw).hexdigest()==sha and raw==(other/p).read_bytes(),'gallery_batch_audit_frozen_code_changed')
        pubref,pub=sidecar(publisher,'publication');_,end=sidecar(publisher,'producer-terminal')
        dryref,dry=sidecar(retirement,'dry');actualref,actual=sidecar(retirement,'execute');retiredref,retired=sidecar(publisher,'retirement')
        require(pub['kind']=='dendr_timelearner2_closed_gallery_publication' and pub['execution']=='completed' and
            pub['validity']=='valid' and pub['source_job']==producer and pub['observations']==17 and
            pub['renderer_invocations']==34 and pub['manifest_files_and_batch_sources_verified'] is True and
            pub['native_model_calls']==0 and end['execution']=='completed' and end['validity']=='valid' and
            end['source_unchanged'] is True and end['renderer_invocations']==34 and end['native_model_calls']==0,
            'gallery_batch_audit_producer_or_publication_incomplete')
        v=pub['packing']['verification'];r=pub['restoration']
        require(v['all_original_bytes_verified'] is True and r['archive_members_verified']==v['files'] and
            r['source_archive_modified'] is False and r['archive_sha256']==pub['references']['bundle/primary.tar.xz']['sha256'],
            'gallery_batch_audit_restoration_incomplete')
        require(dry['execution']==actual['execution']=='completed' and dry['validity']==actual['validity']=='valid' and
            dry['source_unchanged'] is actual['source_unchanged'] is True and dry['contracts_passed']==actual['contracts_passed']==5 and
            dry['native_model_calls']==actual['native_model_calls']==0 and dry['outcome']['state']=='verified_no_deletion' and
            dry['outcome']['files_deleted']==0 and actual['outcome']['state']=='derivatives_retired' and
            actual['outcome']['proof']==dry['outcome']['proof']==retired,'gallery_batch_audit_retirement_proof_changed')
        require(retired['source_job']==producer and retired['publication_job']==publisher and retired['original_objects_deleted']==0 and
            retired['native_model_calls']==0 and len(retired['derivatives'])==6,'gallery_batch_audit_retirement_scope')
        expected_paths={str(PurePosixPath('/home/user/dendr-timelearner2/readbacks')/producer/n) for n in ('package','restored','prepared','figures')}|{
            str(PurePosixPath('/home/user/dendr-timelearner2/readbacks')/publisher/n) for n in ('package','verified-restoration')}
        require({d['path'] for d in retired['derivatives']}==expected_paths,'gallery_batch_audit_six_exact_derivative_paths')
        for ref in [*pub['references'].values(),*retired['original_objects_verified_on_both_storages'],
            q['source_terminal'],q['source_result'],q['phase_result']]:twice(ref)
        index_ref=pub['references']['bundle/bundle.json'];index=load(twice(index_ref));pngs=[]
        for name,record in sorted(index['members'].items()):
            if not (name.startswith('figures/') and name.endswith('.png')):continue
            match=catalog.get((record['sha256'],record['bytes']))
            pngs.append(dict(archive_member=name,**record,accepted_identical_PNG=match))
        require(len(pngs)==85,'gallery_batch_audit_exact_85_PNG_inventory')
        results.append(dict(source_Cal=entry['source_Cal'],source_phase=entry['source_phase'],producer_job=producer,
            publication_job=publisher,publication_reference=pubref,index_reference=index_ref,dry_reference=dryref,
            retirement_reference=actualref,retirement_proof_reference=retiredref,retired_bytes=retired['retired_bytes'],
            retired_files=sum(d['files'] for d in retired['derivatives']),PNG_files=pngs,
            PNGs_reusing_existing_visual_acceptance=sum(p['accepted_identical_PNG'] is not None for p in pngs),SVG_visually_reviewed=False))
    complete=len(results)==len(entries) and not queue_errors
    if require_complete:require(complete,'gallery_batch_audit_not_all_declared_galleries_closed')
    return dict(kind='dendr_timelearner2_finite_Cal_gallery_byte_metadata_audit',schema_version=1,
        declared_galleries=len(entries),completed_verified_galleries=len(results),all_declared_galleries_closed=complete,
        verified_unique_objects=len(verified),verified_unique_bytes=sum(r['bytes'] for r in verified.values()),
        distinct_storages=[primary.storage_id,replica.storage_id],retired_derivative_bytes=sum(r['retired_bytes'] for r in results),
        original_objects_deleted=0,cases=results,queue_errors=queue_errors,prior_queue_errors=prior_errors,
        prior_coordinator_stop_reference=prior_coordinator_stop_reference,scientific_observations_decoded=0,
        new_PNGs_rendered=0,native_model_calls=0,PNG_identity_is_not_physical_model_identity=True,goal_complete=False)

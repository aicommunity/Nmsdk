"""Recover only byte-bound PNG views from an archived Cal gallery on Worker4.

No observation JSON/CSV is decoded, no plot is rendered and no model is called.
The original production archive remains the source; this is a bounded viewer
copy, not a new primary format or an independent scientific DATA audit.
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tarfile
import time
import uuid


def publication_source_job(publication, reference):
    """Recover a missing name only for the exact first archived publication."""
    if publication.get('source_job'):
        return publication['source_job']
    if ('kind' not in publication and 'source_job' not in publication and
            reference.get('sha256') == '1201b348f21bec109b4142bc862383ff26fb8d95ce57f3c61f3ab4da2dcf6a1b' and
            reference.get('bytes') == 3266 and reference.get('study_id') == 'dendr-timelearner2'):
        return 'first-cal-gallery-20261210-a1'
    raise ValueError('gallery_PNG_extract_source_identity_missing')


def validate_publication(publication, reference, source_job):
    """Admit modern publications or two exact immutable legacy publications."""
    modern = publication.get('kind') == 'dendr_timelearner2_closed_gallery_publication'
    legacy = ('kind' not in publication and
              reference.get('sha256') == 'c2dc295f6f262efafa7af7268b0ed1e2aa243f1a7446b54973c91631ce790958' and
              reference.get('bytes') == 3347 and
              reference.get('study_id') == 'dendr-timelearner2' and
              source_job == 'cal-gallery-classic-rs1nf-20261210-a1')
    first = ('kind' not in publication and 'source_job' not in publication and
             reference.get('sha256') == '1201b348f21bec109b4142bc862383ff26fb8d95ce57f3c61f3ab4da2dcf6a1b' and
             reference.get('bytes') == 3266 and reference.get('study_id') == 'dendr-timelearner2' and
             source_job == 'first-cal-gallery-20261210-a1')
    if not ((modern or legacy or first) and publication.get('execution') == 'completed' and
            publication.get('validity') == 'valid' and publication.get('observations') == 17 and
            publication.get('renderer_invocations') == 34 and publication_source_job(publication, reference) == source_job and
            publication.get('native_model_calls') == 0):
        raise ValueError('gallery_PNG_extract_source_not_closed_Cal')
    return ('typed_closed_Cal' if modern else 'exact_pinned_first_Classic_Ns_1nF_480ms'
            if first else 'exact_pinned_legacy_Classic_Rs_1nF_480ms')


def run(controls):
    sys.dont_write_bytecode=True;controls=Path(controls);q=json.loads((controls/'request.json').read_bytes())
    base=Path('/home/user/dendr-timelearner2');host=Path('/home/user/Nmsdk-experiments')
    assert sys.platform=='linux' and controls.parent==base/'controls' and controls.name==q['job_id']
    assert q['kind']=='dendr_timelearner2_closed_Cal_PNG_extract' and q['schema_version']==1
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/dendr-timelearner2-'+q['job_id']+'.service')
    sdk=base/'sdk/historical-python-support-20261207-a1';sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    ctx=ArchiveContext(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data'),'dendr-timelearner2',q['archive_id'],q['storage_id'],'primary')
    root=ctx.checked();before=source_closure(sdk);G=1024**3;M=1024**2
    output=base/'readbacks'/q['job_id'];output.mkdir();published=root/'runs'/q['job_id']
    main=Reservations.open_existing(host/'resource-reservations.sqlite3');volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3')
    lease=disk=None
    try:
        deadline=time.monotonic()+600
        while time.monotonic()<deadline:
            m=Reservations.read_snapshot(host/'resource-reservations.sqlite3')['available']
            d=Reservations.read_snapshot(host/'resource-reservations-disk2tb.sqlite3')['available']
            if m['slots']<1 or m['memory_bytes']<G or m['disk_bytes']<128*M or d['disk_bytes']<64*M:
                time.sleep(5);continue
            require(shutil.disk_usage(base).free>=16*G+128*M and shutil.disk_usage(root).free>=64*G+64*M,'gallery_PNG_extract_disk_floor')
            try:
                attempt='dtl2-PNG-extract-'+uuid.uuid4().hex
                lease=main.reserve(attempt,[dict(path=str(output),access='write'),dict(path=str(sdk),access='read')],
                    ttl_seconds=1200,demands=dict(slots=1,memory_bytes=G,disk_bytes=128*M))
                disk=volume.reserve(attempt,[dict(path=str(p),access='write') for p in (root/'objects',published)],
                    ttl_seconds=1200,demands=dict(disk_bytes=64*M));break
            except ReservationError as e:
                if lease:main.release(lease['token'],note='Viewer admission race; no archive read');lease=None
                if str(e) not in ('reservation_capacity_exhausted','reservation_resource_conflict'):raise
                time.sleep(5)
        require(lease is not None and disk is not None,'gallery_PNG_extract_resources_not_admitted')
        publication=load(resolve(q['publication'],ctx))
        source_profile=validate_publication(publication,q['publication'],q['source_job'])
        refs=publication['references'];index=load(resolve(refs['bundle/bundle.json'],ctx))
        expected={n:r for n,r in index['members'].items() if n.startswith('figures/') and n.endswith('.png')}
        require(len(expected)==85 and sum(r['bytes'] for r in expected.values())<=64*M and
            index['expanded_bytes']<=8*G and refs['bundle/primary.tar.xz']['bytes']<=G,'gallery_PNG_extract_source_ceiling')
        archive=resolve(refs['bundle/primary.tar.xz'],ctx);images=output/'PNG';images.mkdir();seen={};rows=[]
        with tarfile.open(archive,mode='r|xz') as stream:
            for entry in stream:
                name=entry.name
                if name not in expected:continue
                require(name not in seen,'gallery_PNG_extract_duplicate_member')
                parts=Path(name).parts;require(len(parts)==3 and parts[0]=='figures','gallery_PNG_extract_member_scope')
                observation,channel=parts[1].split('-',1)
                require(observation.isdigit() and 0<=int(observation)<17 and channel in ('soma','lt_potential'),'gallery_PNG_extract_condition_scope')
                view='native_event_detail' if name.endswith('-native-detail.png') else 'positive_full_view' if name.endswith('-positive-full.png') else 'standard'
                require(channel=='lt_potential' or view!='native_event_detail','gallery_PNG_extract_view_scope')
                local_name=observation+'-'+channel+'-'+view+'.png';target=images/local_name
                require(not target.exists(),'gallery_PNG_extract_duplicate_view')
                if entry.islnk():
                    require(entry.linkname in seen and expected[entry.linkname]==expected[name],'gallery_PNG_extract_alias_not_bound')
                    shutil.copyfile(seen[entry.linkname],target)
                else:
                    require(entry.isreg() and entry.size==expected[name]['bytes'],'gallery_PNG_extract_nonregular_member')
                    with stream.extractfile(entry) as source,target.open('xb') as dest:shutil.copyfileobj(source,dest,1024**2)
                raw=target.read_bytes();require(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==expected[name],'gallery_PNG_extract_bytes_changed')
                seen[name]=target;rows.append(dict(observation=int(observation),channel=channel,view=view,archive_member=name,
                    local_name=local_name,bytes=len(raw),sha256=expected[name]['sha256']))
                main.heartbeat(lease['token'],ttl_seconds=1200);volume.heartbeat(disk['token'],ttl_seconds=1200)
        require(set(seen)==set(expected) and source_closure(sdk)==before,'gallery_PNG_extract_incomplete_or_SDK_changed')
        result=dict(kind='dendr_timelearner2_closed_Cal_PNG_viewer_copy',schema_version=1,execution='completed',validity='valid',
            source_job=q['source_job'],publication=q['publication'],source_profile=source_profile,source_primary=refs['bundle/primary.tar.xz'],rows=rows,
            PNG_files=85,source_unchanged=True,source_closure=before,scientific_observations_decoded=0,
            PNG_or_SVG_rendered=0,native_model_calls=0,visually_reviewed=False)
        write_json_record(output/'result.json',result,output_root=output);published.mkdir()
        ref=store(output/'result.json',ctx);write_json_record(published/'viewer-copy.json.archive.json',ref,output_root=published)
        write_json_record(output/'terminal.json',dict(execution='completed',validity='valid',reference=ref,native_model_calls=0),output_root=output)
    except BaseException as e:
        write_json_record(output/'failure.json',dict(error=repr(e),native_model_calls=0,automatic_retry=False),output_root=output);raise
    finally:
        if disk:volume.release(disk['token'],note='Closed archive PNG viewer bytes copied; no observations decoded')
        if lease:main.release(lease['token'],note='Bounded PNG archive extraction closed; SDK and primary preserved')


if __name__=='__main__':run(sys.argv[1])

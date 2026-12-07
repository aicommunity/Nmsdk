from pathlib import Path
import datetime,json,sys,os,hashlib,traceback,resource
c=Path(sys.argv[1]);b=Path('/home/user/timelearner-refactor');s=b/'source-n0-length-policy-tools-elder-ay20';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import _root,_configured_root,store
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity,_same_process
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.runtime import file_record
resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3));registry=Reservations.open_existing(b/'resource-reservations.sqlite3');lease=None
def write(p,v):
    with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
    write(c/'owner.json',_identity());out=b/'readbacks/classic-n0-length-policy4-elder-ay21';controller=out.with_name(out.name+'-controller')
    assert not _same_process(json.loads((controller/'supervisor-identity.json').read_bytes()))
    assert all(inspect(p.parent)['all_processes_closed']for root in (out,controller)for p in root.rglob('owned-unit.json'))
    t=json.loads((out/'terminal.json').read_bytes());assert t['execution']=='completed'and t['training_outcome']=='budget_exhausted'
    a=_root(_configured_root(None));op=c;assert __import__('shutil').disk_usage(b).free >= 19*1024**3
    lease=registry.reserve(c.name,[dict(path=str(out),access='read'),dict(path=str(controller),access='read'),dict(path=str(c),access='write')],ttl_seconds=3600,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=3*1024**3))
    write(c/'reservation.json',lease)
    files={};aliases=[];roots=[('science',out),('controller',controller)]
    for prefix,root in roots:
        for p in root.rglob('*'):
            if p.is_file():
                resolved=p.resolve(strict=True);assert resolved.is_relative_to(root)
                logical=prefix+'/'+p.relative_to(root).as_posix();files[logical]=resolved
                if p.is_symlink():aliases.append(dict(logical=logical,source=str(p),target=os.readlink(p),restoration='regular file with identical target bytes'))
    control=b/'requests/classic-n0-length-policy4-elder-ay21'
    for name in ('request.json','runtime.json','input/original-job.json','input/original-initial-state.json','input/declared-policy4.json'):
        files['controls/'+name]=control/name
    write(c/'source-files.json',{n:dict(path=str(p),bytes=p.stat().st_size)for n,p in files.items()})
    package=create_native_bundle(files,op/'package',dictionary_bytes=32*1024**2,deduplicate_content=True)
    write(c/'archive-prepared.json',dict(members=len(files),archive_bytes=package['archive_bytes'],expanded_bytes=package['expanded_bytes'],local_package=str(op/'package')));registry.release(lease['token'],note='Local archive preparation closed; publication to external CAS uses a separate filesystem and exact immutable object copies');lease=None
    assert __import__('shutil').disk_usage(a).free >= 16*1024**3+3*package['archive_bytes']
    primary=store(op/'package/primary.tar.xz',a);bundle=store(op/'package/bundle.json',a)
    op=a/'operations/timelearner/Elder-N0-policy4-full-primary-di32';op.mkdir()
    record=dict(kind='timelearner_closed_Elder_N0_policy4_full_primary_archive',schema_version=1,members=len(files),archive_bytes=package['archive_bytes'],expanded_bytes=package['expanded_bytes'],primary=primary,bundle=bundle,operation=str(op),aliases=aliases,source_terminal=t,independent_restore_verified=False,full_primary_training_audit=False,source_files_deleted=False,scientific_verdict=None)
    write(op/'catalog-record.json',record);write(c/'terminal.json',record)
except BaseException as e:
    write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),source_files_deleted=False));raise
finally:
    if lease is not None:registry.release(lease['token'],note='Closed Train archive compression finished; no source data deleted, independent restore still required')

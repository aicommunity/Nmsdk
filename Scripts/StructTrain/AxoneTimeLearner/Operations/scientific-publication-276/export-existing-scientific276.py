"""Copy closed scientific delivery artifacts; do not calculate or edit originals."""
import ast,hashlib,json,shutil,socket,subprocess,sys,traceback
from datetime import datetime,timezone
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\732244a2');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'scientific-publication276-source-01';OUT=C/'scientific-publication276-export-owner-01'
REVIEW=DATA/'Reviews/scientific-publication276-export-01';DEST=DATA/'PublicationStaging/2026-12-06-existing-materials-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
MEDIA={'.docx','.pdf','.png','.svg','.xlsx','.csv','.tsv','.html','.md'}
MAXIMUM_BYTES=512*1024**2
def read(p):
    p=Path(p);assert p.stat().st_size<=1024**2,'metadata_size_budget'
    return json.loads(p.read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def save(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def natural(j):return j['execution']=='completed'and j['validity']=='valid'and j['returncode']==0 and j['all_processes_closed']and not j['descendants_terminated']
def worker():
    state=dict(kind='axone_existing_scientific276_export',finished=False,complete=False,models_executed=False,scientific_values_recomputed=False,original_files_moved=False)
    try:
        publication=read(OWN/'publication.json');pack=C/publication['pack']['name'];assert record(pack)=={k:publication['pack'][k]for k in('bytes','sha256')}
        with pack.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
        raw=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',publication['root_commit']+':'+publication['workspace_path']],creationflags=0x08000000)
        assert raw==Path(__file__).read_bytes()and record(__file__)==publication['entry_record'];ast.parse(raw)
        marker=read(DATA/'archive.root.json');assert marker['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154'and marker['volume_serial']=='CC129017'
        assert not DEST.exists()and shutil.disk_usage(DATA).free>=64*1024**3+MAXIMUM_BYTES
        packages=[]
        for parent in(DATA/'Experiments',DATA/'VisualReviews'):
            for path in sorted(parent.iterdir()):
                if path.is_dir()and('figures'in path.name or path.name.startswith('p5-synthesis-')):packages.append(path)
        candidates=[];total=0;package_names=[]
        for package in packages:
            assert not package.is_symlink()and not package.is_junction()
            files=[];media=False
            for p in package.rglob('*'):
                assert not p.is_symlink()and not p.is_junction(),'source_reparse_point'
                if not p.is_file():continue
                if p.suffix.lower()in MEDIA:media=True;files.append(p)
                elif p.parent==package and p.suffix.lower()=='.json'and p.stat().st_size<=1024**2:files.append(p)
            if not media:continue
            package_names.append(package.relative_to(DATA).as_posix())
            for p in files:
                rel=p.relative_to(DATA).as_posix();assert p.stat().st_size<=64*1024**2,'individual_export_limit'
                total+=p.stat().st_size;assert total<=MAXIMUM_BYTES,'total_export_limit'
                candidates.append((p,rel));assert len(candidates)<=4096,'export_file_count_limit'
        assert candidates;DEST.mkdir(parents=True);records=[]
        for p,relative in candidates:
            before=record(p);target=DEST/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
            assert record(p)==record(target)==before,'copy_changed_or_source_was_active'
            records.append(dict(relative_path=relative,original_path=str(p),**before))
        manifest=dict(kind='axone_existing_scientific_material_delivery',schema_version=1,complete=True,created_utc=datetime.now(timezone.utc).isoformat(),
            local_publication_root=r'E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner',source_archive_id=marker['archive_id'],
            server_staging=str(DEST),packages=package_names,files=records,models_executed=False,scientific_values_recomputed=False,
            source_archives_remain_authoritative=True,original_files_moved=False,
            scope='Existing scientific figures/tables/text and compact sidecars. Includes historical unsuccessful render versions without changing their status.')
        save(DEST/'delivery-manifest.json',manifest)
        assert all(record(r['original_path'])=={k:r[k]for k in('bytes','sha256')}for r in records)
        state.update(complete=True,packages=len(package_names),files=len(records),total_bytes=total,staging=str(DEST),manifest=record(DEST/'delivery-manifest.json'))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(Path.cwd()/'verification.json',state);return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir();state=dict(kind='axone_scientific276_export_owner',finished=False,complete=False,models_executed=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,memory_bytes=1024**3,maximum_processes=12,maximum_wall_seconds=1800)as worker_job:job=worker_job.wait()
        state['owned_job']=job;save(OUT/'result.json',state);assert natural(job)
        proof=read(REVIEW/'verification.json');assert proof['finished']and proof['complete'];state.update(complete=True,verification=proof)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())

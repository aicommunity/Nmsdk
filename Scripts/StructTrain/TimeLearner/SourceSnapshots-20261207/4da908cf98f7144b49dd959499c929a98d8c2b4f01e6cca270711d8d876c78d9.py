from pathlib import Path
import os,sys,json,hashlib,subprocess,tarfile,gzip,traceback
base=Path('C:/Projects/TimeLearnerWorker');source=base/'source-cross-platform-recognition-images-a2'
sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute,_Windows
import ctypes as C
from ctypes import wintypes as W
name='windows-elder-baseline-threshold-primary-a1';out=base/'jobs'/name;controls=base/'controls/elder-baseline-threshold-primary-a1'
mode=sys.argv[1] if len(sys.argv)>1 else 'launch'
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def git(p,*args):return subprocess.check_output(['git','-C',str(p),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
folders=[('baseline-job',base/'jobs/windows-elder-single-sweep-baseline8-a1'),('baseline-audit-job',base/'jobs/windows-elder-baseline8-audit-recovery-a1'),('threshold-job',base/'jobs/windows-elder-fixed-threshold8-a1'),('baseline-controls',base/'controls/elder-single-sweep-baseline8-a1'),('baseline-audit-controls',base/'controls/elder-baseline8-audit-recovery-a1'),('threshold-controls',base/'controls/elder-fixed-threshold8-a1')]
def closed():
    assert json.loads((folders[1][1]/'terminal.json').read_bytes())['full_retained_baseline8_audit_passed']
    assert json.loads((folders[2][1]/'terminal.json').read_bytes())['actual_fixed_threshold8_passed']
    kernel=C.WinDLL('kernel32',use_last_error=True)
    opened=kernel.OpenJobObjectW;opened.argtypes=[W.DWORD,W.BOOL,W.LPCWSTR];opened.restype=W.HANDLE
    records=[]
    for folder in [folders[0][1]/'native-process',folders[0][1]/'audit-process',folders[1][1]/'process',*(folders[2][1]/(phase+'-process') for phase in ('prepare','native','audit'))]:
        ownership=json.loads((folder/'owned-process.json').read_bytes());result=json.loads((folder/'result.json').read_bytes())
        assert result['all_processes_closed']
        h=opened(4,False,ownership['job_name'])
        if h:_Windows().close(h);raise AssertionError('original_job_still_present')
        assert C.get_last_error()==2
        records.append(dict(folder=str(folder),ownership=ownership,result=result,kernel_job_absent=True))
    return records
if mode=='collect':
    closure=closed();records={};files=[];total=0
    for role,folder in folders+[('collector-controls',controls)]:
        assert folder.is_dir() and not folder.is_symlink() and not folder.is_junction()
        if role.endswith('controls'):
            assert not git(folder,'status','--porcelain','--untracked-files=all')
            entries=[folder/os.fsdecode(p) for p in subprocess.check_output(['git','-C',str(folder),'ls-files','-z'],creationflags=subprocess.CREATE_NO_WINDOW).split(b'\0') if p]
            bundle=out/(role+'.bundle');subprocess.run(['git','-C',str(folder),'bundle','create',str(bundle),'--all'],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
            entries=sorted(entries)
        else:
            entries=[]
            for directory,children,names in os.walk(folder,followlinks=False):
                for leaf in children+names:
                    p=Path(directory)/leaf;assert not p.is_symlink() and not p.is_junction(),str(p)
                entries.extend(Path(directory)/leaf for leaf in names)
        for p in entries:
            relative=role+'/'+p.relative_to(folder).as_posix();assert relative not in records
            stat=p.stat();assert p.is_file();record=file_record(p);total+=record['size'];assert total<8*1024**3
            records[relative]=dict(bytes=record['size'],sha256=record['sha256'],mtime_ns=stat.st_mtime_ns);files.append((relative,p))
        if role.endswith('controls'):
            relative='control-history/'+bundle.name;record=file_record(bundle);records[relative]=dict(bytes=record['size'],sha256=record['sha256'],mtime_ns=bundle.stat().st_mtime_ns);files.append((relative,bundle))
    assert json.loads((folders[2][1]/'source-before-after.json').read_bytes())['before']==json.loads((folders[2][1]/'source-before-after.json').read_bytes())['after']
    manifest=dict(kind='timelearner_recovered_elder_native_baseline_and_fixed_threshold_primary',schema_version=1,
        files=records,regular_members=len(records),regular_bytes=sum(r['bytes'] for r in records.values()),
        source_primary_catalog='experiments/2026-11-18/single-complete-sweep-branch/interrupted-export-primary-a2.json',
        source_primary_sha256='ccfc316d1da3d9ee84f66092e02c674153891c0aaef7a6ff44d9ca9cc711ec85',
        original_model_sha256='57a8934db33b34ec819440f677a4cd1af6109df2813068356cec3ea55357cccd',
        native_root='28f748a17c9ff870790c263d563ad268c77219f1',native_pulse='5f8b281fc1d679ae7927f7ad7410d3ff675a522a',
        actor_root='72071842c9abcb65d9e177d92c675106ef4e41dd',threshold=.09874840158355691,
        counts=dict(TP=1,FP=1,FN=0,TN=6),training_completed=False,independent_evaluation=False,
        original_failed_baseline_audit_preserved=True,kernel_closure=closure,scientific_verdict=None)
    write(out/'manifest.json',manifest)
    archive=out/'primary.tar.gz'
    with archive.open('xb') as raw:
        with gzip.GzipFile(fileobj=raw,mode='wb',mtime=0,compresslevel=6) as compressed:
            with tarfile.open(fileobj=compressed,mode='w|') as tar:
                for relative,p in [('manifest.json',out/'manifest.json'),*files]:
                    before=p.stat();header=tarfile.TarInfo(relative);header.size=before.st_size;header.mtime=0;header.mode=0o600
                    with p.open('rb') as stream:tar.addfile(header,stream)
                    assert (p.stat().st_size,p.stat().st_mtime_ns)==(before.st_size,before.st_mtime_ns)
                    if relative in records:assert file_record(p)['sha256']==records[relative]['sha256']
    write(out/'archive-file.json',file_record(archive));closed();sys.exit(0)
assert mode=='launch' and not out.exists() and not controls.exists();closed()
out.mkdir();controls.mkdir();(controls/'producer.py').write_bytes(Path(__file__).read_bytes())
write(controls/'scope.json',dict(operation='lossless collection of closed original baseline/audit/actual fixed-threshold jobs',native_run=False,train=False,threshold_reselection=False,maximum_expanded_bytes=8*1024**3))
manifest=json.loads((base/'controls/elder-fixed-threshold8-a1/python-runtime.json').read_bytes())
manifest['app_ini']=file_record(controls/'scope.json');manifest['build_flags']['role']='closed_Elder_primary_archive_collection'
manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity']);write(controls/'runtime.json',manifest)
(controls/'.gitattributes').write_text('* -text\n');git(controls,'init','-q');git(controls,'config','user.name','TimeLearner Agent');git(controls,'config','user.email','timelearner@local');git(controls,'add','-f','.');git(controls,'commit','-qm','Preserve actual Elder baseline, rejected first audit and verified fixed-threshold primary')
write(out/'controls.json',dict(commit=git(controls,'rev-parse','HEAD'),directory=str(controls)))
passed=False
try:
    result=execute(manifest,['-B','-X','utf8',str(controls/'producer.py'),'collect'],source,out/'process',memory_bytes=2*1024**3,maximum_processes=8,maximum_wall_seconds=3600,lock_file=base/'locks/worker.lock')
    write(out/'process-result.json',result);assert result['execution']=='completed' and result['validity']=='valid' and result['all_processes_closed'],result
    assert file_record(out/'primary.tar.gz')==json.loads((out/'archive-file.json').read_bytes());passed=True
except Exception as error:write(out/'exception.json',dict(reason=type(error).__name__+': '+str(error),traceback=traceback.format_exc()));raise
finally:write(out/'terminal.json',dict(primary_collected=passed,central_archive_published=False,scientific_verdict=None))
print(json.dumps(dict(job=name,passed=passed,archive=json.loads((out/'archive-file.json').read_bytes()))))

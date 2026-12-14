"""Import finite original context packets into a new isolated server receiver."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OUT=C/'p8-reader607-context-frozen-01'
PACKETS=C/'p8-reader607-context-packs-01'
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
sys.path[:0]=[str(C),str(C/'p8-peer604-source-01'),str(SDK)]


def command(*args,stdin=None):
    result=subprocess.run([GIT,*args],stdin=stdin,capture_output=True,timeout=20,creationflags=0x08000000)
    if result.returncode:raise ValueError('reader607_private_Git_failed')
    return result.stdout


def worker():
    import p8_cohort_independent_reading as reader
    os.environ['GIT_NO_LAZY_FETCH']='1'
    manifest=json.loads((PACKETS/'context-source-packs.json').read_bytes())
    receiver=OUT/'git-receiver';command('init','--bare','--quiet','--template=',str(receiver))
    for row in manifest['packs']:
        path=PACKETS/row['name'];raw=path.read_bytes()
        if len(raw)!=row['bytes'] or hashlib.sha256(raw).hexdigest()!=row['sha256']:raise ValueError('packet_changed')
        with path.open('rb') as stream:command('-C',str(receiver),'index-pack','--stdin',stdin=stream)
    inventory=json.loads(Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-cohort-reader-context-candidate-01\source-inventory.json').read_bytes())
    directory=OUT/'modules';directory.mkdir();records={}
    for row in inventory['files']:
        raw=command('-C',str(receiver),'show',row['root_commit']+':'+row['workspace_path'])
        if len(raw)!=row['bytes'] or hashlib.sha256(raw).hexdigest()!=row['sha256']:raise ValueError('original_context_blob_changed')
        (directory/row['name']).write_bytes(raw);records[row['name']]={k:row[k] for k in ('bytes','sha256')}
    if len(records)!=19:raise ValueError('complete_context_required')
    parent=reader.load_reader_context(directory,records)
    result=dict(complete=True,source_files=19,isolated_original_packets_imported=2,
        records=records,parent_module=str(parent.__file__),models_executed=False,whole_TrainCal_read=False)
    (OUT/'verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(dict(complete=True,source_files=19,isolated_receiver=str(receiver),models_executed=False)))
    return 0


if __name__=='__main__':
    if sys.argv[1:]==['--worker']:raise SystemExit(worker())
    OUT.mkdir(exist_ok=False)
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    import bounded_windows_job_membership as bounded
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=OUT/'owned-job',
        memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=600) as job:
        bounded.install(job);closed=job.wait()
    (OUT/'owner.json').write_text(json.dumps(closed,indent=2),encoding='utf-8')
    raise SystemExit(0 if closed['returncode']==0 and closed['all_processes_closed'] else 1)

"""Bounded metadata-only source audit; no model, allocation or archive mutation."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OUT=C/'p8-reader606-source-audit-01'
CONTEXT=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-cohort-reader-context-candidate-01')
sys.path[:0]=[str(C),str(C/'p8-peer604-source-01'),str(SDK)]


def worker():
    result=dict(complete=False,models_executed=False,new_reservations_created=False,whole_TrainCal_read=False)
    try:
        import p8_cohort_independent_reading as reader
        inventory=json.loads((CONTEXT/'source-inventory.json').read_bytes());records={}
        git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
        for row in inventory['files']:
            done=subprocess.run([git,'-C',r'C:\Projects\nmsdk-axone-timelearner','show',row['root_commit']+':'+row['workspace_path']],
                capture_output=True,timeout=10,creationflags=0x08000000)
            if done.returncode or len(done.stdout)!=row['bytes'] or hashlib.sha256(done.stdout).hexdigest()!=row['sha256']:
                raise ValueError('reader606_original_Git_blob_mismatch_'+row['name'])
            records[row['name']]={k:row[k] for k in ('bytes','sha256')}
        failures=[]
        for label in ('missing','hash'):
            changed={k:dict(v) for k,v in records.items()}
            if label=='missing':changed.pop('model_identity.py')
            else:changed['model_identity.py']['sha256']='0'*64
            before=dict(sys.modules)
            try:reader.load_reader_context(CONTEXT,changed)
            except ValueError:pass
            else:raise ValueError('reader606_bad_source_accepted_'+label)
            if any(sys.modules.get(k) is not v for k,v in before.items()):raise ValueError('reader606_existing_namespace_changed')
            failures.append(label)
        parent=reader.load_reader_context(CONTEXT,records)
        result.update(complete=True,original_Git_blobs_verified=len(records),source_failures_rejected=failures,
            actual_full_reader_context_imported=True,parent_module=str(parent.__file__))
    except Exception:result['error']=traceback.format_exc()
    (OUT/'verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result));return 0 if result['complete'] else 1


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

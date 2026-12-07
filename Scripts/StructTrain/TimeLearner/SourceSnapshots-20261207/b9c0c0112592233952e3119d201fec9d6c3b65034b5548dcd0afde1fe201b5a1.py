from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
old='M40-final-current-CLI-routes-independent-20261205-r1';job='M40-final-current-CLI-routes-independent-20261205-r2';C=T/(job+'-controls');assert not C.exists();C.mkdir()
q=json.loads((T/(old+'-controls/request.json')).read_bytes());worker=(T/(old+'-controls/worker.py')).read_text('utf8');worker=worker.replace('import os,sys,json,subprocess,hashlib,traceback,shutil','import os,sys,json,subprocess,hashlib,traceback,shutil,time')
needle="            record=item[field];r=file_record(restored/'source-results'/Path(record['path']).name)\n            req((r['size'],r['sha256'])==(record['size'],record['sha256']),'CLI_reader_original_log:'+item['id'])"
assert worker.count(needle)==1
replacement="            record=item[field];path=restored/'source-results'/Path(record['path']).name\n            for attempt in range(2):\n                raw=path.read_bytes();req((len(raw),hashlib.sha256(raw).hexdigest())==(record['size'],record['sha256']),'CLI_reader_original_log:'+item['id'])\n                if attempt==0:time.sleep(.02)"
worker=worker.replace(needle,replacement).replace('all_original_output_bytes_verified=True,','all_original_output_bytes_verified=True,fresh_restored_log_bytes_checked_twice=True,')
ast.parse(worker,feature_version=(3,10));(C/'worker.py').write_bytes(worker.encode());(C/'prior-failure.json').write_bytes((T/'tl-final-current-CLI-independent-current-20261205.json').read_bytes())
q.update(job_id=job,unit='tl-'+job,worker_sha256=hashlib.sha256(worker.encode()).hexdigest(),prior_reader_failure='r1 restoration completed; fresh CIFS top-help stdout metadata lag caused strict file_record failure. New r2 checks two full reads of new restored logs against exact archived length/SHA. Original SDK/runtime/source checks unchanged; no CLI/model reruns.')
(C/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
v=control_dispatch('17',q['base'],job,C,memory=512*1024**2,wall=420);(T/(job+'-dispatch.json')).write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))

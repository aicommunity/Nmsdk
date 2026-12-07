from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
old='Elder-final-current-CLI-routes-primary-20261205-r1';job='Elder-final-current-CLI-routes-primary-20261205-r2';C=T/(job+'-controls');assert not C.exists();C.mkdir()
q=json.loads((T/(old+'-controls/request.json')).read_bytes());worker=(T/(old+'-controls/worker.py')).read_text('utf8');assert worker.count('dictionary_bytes=1024**2')==1;worker=worker.replace('dictionary_bytes=1024**2','dictionary_bytes=8*1024**2').replace("for n in ('request.json','worker.py'):","for n in ('request.json','worker.py','prior-archive-failure.json'):")
ast.parse(worker,feature_version=(3,10));(C/'worker.py').write_bytes(worker.encode());(C/'prior-archive-failure.json').write_bytes((T/'tl-final-current-CLI-primary-current-20261205.json').read_bytes())
q.update(job_id=job,unit='tl-'+job,worker_sha256=hashlib.sha256(worker.encode()).hexdigest(),prior_archive_failure_preserved='r1 unsupported1MiB LZMA dictionary, before archive write; production allows8/32/64/128MiB. New8MiB dictionary, same original17 checks; no command or test repeated.')
(C/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
v=control_dispatch('11',q['base'],job,C,memory=512*1024**2,wall=420);(T/(job+'-dispatch.json')).write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))

from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
job='Worker4-direct-component16-independent-primary-20261205-r1';C=T/(job+'-controls');assert not C.exists();C.mkdir()
worker=(T/'tl_component16_independent_worker_20261205.py').read_bytes();ast.parse(worker,feature_version=(3,10));(C/'worker.py').write_bytes(worker)
source=json.loads((T/'tl-final-direct16-recovery-r2-primary-result-20261205.json').read_bytes())['terminal.json']
q=dict(kind='timelearner_direct_component16_independent_reader_request',schema_version=1,job_id=job,unit='tl-'+job,base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/migration467-cli-c1d0173582e1-20261205',actor_commit='c1d0173582e1a07924c044c875ee96c6ffe879c5',data='/mnt/disk2tb/Nmsdk-StructTrainExpData',archive='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',data_registry='/home/user/Nmsdk-experiments/closed-cadence-data2-volume-20261201.sqlite3',catalogue=source['catalogue'],worker_sha256=hashlib.sha256(worker).hexdigest(),purpose='Restore all279 original/control/result/GTest files10.24MB from Elder archive and independently verify original16 test XML,242 exact dependency sources and original Git-control bundle. No original Elder paths, source repair or compiler/test/Native calls. Preserve missing upstream GTest Git provenance and original postcheck failures.512MiB Main/cgroup,64MiB local and128MiB Data2 reserve,32GiB floor.')
(C/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
v=control_dispatch('4',q['base'],job,C,memory=512*1024**2,wall=900);(T/(job+'-dispatch.json')).write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))

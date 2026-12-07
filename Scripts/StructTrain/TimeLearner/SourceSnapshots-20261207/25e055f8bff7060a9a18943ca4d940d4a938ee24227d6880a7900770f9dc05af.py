from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
job='Worker4-ClassicNsFast3-interrupted-source-independent-20261205-r1';C=T/(job+'-controls');assert not C.exists();C.mkdir()
worker=(T/'tl_final_ClassicNsFast_interrupted_source_reader_20261205.py').read_bytes();ast.parse(worker,feature_version=(3,10));(C/'worker.py').write_bytes(worker)
v=json.loads((T/'tl-final-ClassicNsFast-source-archive-r2-current-20261205.json').read_bytes());cat=v['terminal.json']['catalogue']
q=dict(kind='timelearner_interrupted_ClassicNsFast3_independent_source_reader_request',schema_version=1,job_id=job,unit='tl-'+job,base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/migration467-cli-c1d0173582e1-20261205',actor_commit='c1d0173582e1a07924c044c875ee96c6ffe879c5',data='/mnt/disk2tb/Nmsdk-StructTrainExpData',archive='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',data_registry='/home/user/Nmsdk-experiments/closed-cadence-data2-volume-20261201.sqlite3',catalogue=cat,worker_sha256=hashlib.sha256(worker).hexdigest(),purpose='Restore all1619 available interrupted source files2.757GB from44MB external primary; verify original3 records, DATA4 physical identity and434 budget-exhausted probes, saved source-host7group closure and original controls Git bundle. No original M40 paths, live foreign-host binding inspect, history completion claim, Native or Train.1GiB Main/64MiB local and4GiB shared reservation,32GiB floors.')
(C/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
v=control_dispatch('4',q['base'],job,C,memory=1024**3,wall=6000);(T/(job+'-dispatch.json')).write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))

from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
job='Jump12-migration467-independent-archive-and-CLI-20261205-r1';C=T/(job+'-controls');assert not C.exists();C.mkdir()
worker=(T/'tl_acceptance_archive_reader_worker_20261205.py').read_text('utf8')
replacements={"declaration['expected_source_records'] == 463":"declaration['expected_source_records'] == q['expected_source_records']",
 "'acceptance_reader_463_scope'":"'acceptance_reader_declared_record_scope'",
 "O/'cli/migration-cli-463/positive.json'":"O/('cli/migration-cli-'+str(q['expected_source_records'])+'/positive.json')",
 "O/'cli/migration-cli-463/restored-path-negative.json'":"O/('cli/migration-cli-'+str(q['expected_source_records'])+'/restored-path-negative.json')",
 "archives=2, source_records_verified=463":"archives=len(q['catalogues']), source_records_verified=q['expected_source_records']",
 "validity='complete_independent_archives_and_rebuilt463_CLI'":"validity='complete_independent_archive_and_rebuilt_declared_CLI'"}
for before,after in replacements.items():assert worker.count(before)==1,(before,worker.count(before));worker=worker.replace(before,after)
runner=(T/'tl_acceptance_archive_reader_runner_20261205.py').read_text('utf8').replace('expected_source_records=463',"expected_source_records=declaration['expected_source_records']").replace('restored463_production_CLI_test_failed','restored_declared_production_CLI_test_failed')
for name,text in [('worker.py',worker),('runner.py',runner)]:ast.parse(text,feature_version=(3,10));(C/name).write_bytes(text.encode())
source=json.loads((T/'tl-final-migration467-primary-current-20261205.json').read_bytes())['terminal.json']
q=dict(kind='timelearner_independent_acceptance_archive_reader',schema_version=1,job_id=job,unit='tl-'+job,base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/matched-physical-485c2ee51047-20261204',actor_commit='485c2ee51047cc7fc4931d96ce7c1eb20835f9a1',data='/mnt/disk2tb/Nmsdk-StructTrainExpData',archive='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',data_registry='/home/user/Nmsdk-experiments/closed-cadence-data2-volume-20261201.sqlite3',catalogues={'migration_cli':dict(reference=source['catalogue'],members=62)},expected_source_records=467,worker_sha256=hashlib.sha256(worker.encode()).hexdigest(),runner_sha256=hashlib.sha256(runner.encode()).hexdigest(),minimum_metadata_free_bytes=32*1024**3,maximum_local_bytes=256*1024**2,purpose='Independent .12 restoration of all62 files49.9MB from .4 production467 archive; rebuild exact Root/Bin/Pulse metadata repositories and actor locally; rerun actual production CLI467+restored-path negative without any original .4 source paths. Reused400+463 packet map restored from archive. Main2GiB includes parent1536MiB+child512MiB; local256MiB,Data2 128MiB,32GiB floor. No scientific Native/Train or archived scripts.')
(C/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
v=control_dispatch('12',q['base'],job,C,memory=1536*1024**2,wall=1800);(T/(job+'-dispatch.json')).write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))

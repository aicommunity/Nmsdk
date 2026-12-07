from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
job='Jump12-final-ClassicNs-Fast3-DATA4-baseline8-20261205-r1';C=T/(job+'-controls');assert not C.exists();C.mkdir()
prior=T/'Jump12-L8-actual-DATA4-baseline8-20261203-r1-controls'
worker=(prior/'worker.py').read_text('utf8')
old="source_record=file_record(M);runtime_record=file_record(R);S=Path(q['sdk_source'])"
new="source_record=file_record(M);runtime_record=file_record(R);require(source_record==q['source_model_record'] and runtime_record==q['runtime_record'],'Fast3_original_model_or_runtime_changed');S=Path(q['sdk_source'])"
assert worker.count(old)==1;worker=worker.replace(old,new)
old="source_Native_execution='process_error_oom_kill'";assert worker.count(old)==1;worker=worker.replace(old,"source_Native_execution='timeout'")
worker=worker.replace('L8_','Fast3_');ast.parse(worker,feature_version=(3,10));(C/'worker.py').write_bytes(worker.encode())
patterns=json.loads((prior/'patterns.json').read_bytes())
branchq=json.loads((T/'Jump12-final-BranchNs-Fast3-DATA4-frozen8-20261205-r1-controls/request.json').read_bytes())
assert patterns==branchq['trials']
(C/'patterns.json').write_text(json.dumps(patterns,indent=2)+'\n','utf8')
native=json.loads((T/'tl-final-ClassicNsFast-native-import-actual-model-20261205.json').read_bytes());runtime=json.loads((T/'tl-final-ClassicNsFast-new-import-runtime-20261205.json').read_bytes())
q=dict(kind='timelearner_final_ClassicNsFast3_actual_recovery_baseline',schema_version=1,job_id=job,unit='tl-'+job,base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/matched-physical-485c2ee51047-20261204',actor_commit=runtime['actor_commit'],source_model=native['model']['path'],source_model_record=native['model'],runtime_manifest=runtime['record']['path'],runtime_record=runtime['record'],sdk_source='/home/user/Nmsdk-builds/Jump12-H1-native-SDK-20261203-r2/source',import_terminal=native['terminal_record']['path'],native_import_terminal=native['terminal_record'],worker_sha256=hashlib.sha256(worker.encode()).hexdigest(),patterns_sha256=hashlib.sha256((C/'patterns.json').read_bytes()).hexdigest(),purpose='Real frozen baseline8 of actual native identity-imported Classic/Ns/Fast3 DATA after33000s source timeout during publication. Native import preserved exact model_revision3bc641; original434 probes, incomplete history and capture remain negative. Whole2s reset-per-trial windows, source threshold100; propose Historical Same-Matrix candidate only from complete observations. No Train/template/certificate.12GiB Main total,8GiB contained Native,2GiB output,32GiB floor.')
(C/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
v=control_dispatch('12',q['base'],job,C,memory=14*1024**3,wall=4800)
(T/(job+'-dispatch.json')).write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))

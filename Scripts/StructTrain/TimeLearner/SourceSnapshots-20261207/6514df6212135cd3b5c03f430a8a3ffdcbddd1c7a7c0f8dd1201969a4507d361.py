from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
job='Jump12-final-ClassicNs-Fast3-native-threshold-20261205-r1';C=T/(job+'-controls');assert not C.exists();C.mkdir()
worker=(T/'Jump12-L8-native-threshold-candidate-20261203-r1-controls/worker.py').read_text('utf8')
worker=worker.replace('L8_','Fast3_').replace('complete L8 baseline','complete Classic Ns Fast3 baseline')
needle=" P=Path(q['baseline']);proposal=P/'threshold-proposal.json';terminal=json.loads((P/'terminal.json').read_bytes())"
assert worker.count(needle)==1
worker=worker.replace(needle," if file_record(Path(q['source_model']))!=q['source_model_record'] or file_record(Path(q['runtime']))!=q['runtime_record']:raise ValueError('Fast3_original_model_or_runtime_changed')\n"+needle)
ast.parse(worker,feature_version=(3,10));(C/'worker.py').write_bytes(worker.encode())
n=json.loads((T/'tl-final-ClassicNsFast-native-import-actual-model-20261205.json').read_bytes());r=json.loads((T/'tl-final-ClassicNsFast-new-import-runtime-20261205.json').read_bytes());b=json.loads((T/'tl-final-ClassicNsFast-baseline-near-close-20261205.json').read_bytes())
q=dict(kind='timelearner_final_ClassicNsFast3_actual_baseline_native_threshold',schema_version=1,job_id=job,unit='tl-'+job,base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/matched-physical-485c2ee51047-20261204',sdk='/home/user/Nmsdk-builds/Jump12-H1-native-SDK-20261203-r2/source',source_model=n['model']['path'],source_model_record=n['model'],runtime=r['record']['path'],runtime_record=r['record'],baseline='/home/user/Nmsdk-experiments/readbacks/Jump12-final-ClassicNs-Fast3-DATA4-baseline8-20261205-r1',proposal=b['terminal.json']['threshold_proposal'],threshold=b['threshold-proposal.json']['threshold'],worker_sha256=hashlib.sha256(worker.encode()).hexdigest(),purpose='Production native threshold edit on actual identity-imported diagnostic Fast3 DATA; original33000s Train timeout and incomplete capture preserved. Complete8 baseline candidate0.02342413248481376; no calibration or new Train. Native8GiB plus controller1GiB, production Main9GiB reservation,32GiB disk floor.')
(C/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
v=control_dispatch('12',q['base'],job,C,memory=1024**3,wall=4200);(T/(job+'-dispatch.json')).write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))

from pathlib import Path
import ast,json,hashlib,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
D=T/'Jump12-physical-before-history-native10-20261202-controls';p=D/'reader.py';lines=p.read_text('utf8').splitlines();lines=["with output.open('x',encoding='utf8')as f:json.dump(value,f,indent=2)"if line.startswith('with output.open(')else line for line in lines];p.write_text('\n'.join(lines)+'\n','utf8');ast.parse(p.read_text('utf8'),feature_version=(3,10))
plan=json.loads((D/'source-plan.json').read_bytes());plan['job_id']='Jump12-physical-before-history-native10-20261202';plan['unexecuted_Worker4_preparation']='Worker4 cache referenced absent tools and gcc9; no source/build/job changed there.';(D/'source-plan.json').write_text(json.dumps(plan,indent=2)+'\n','utf8')
q=json.loads((D/'request.json').read_bytes());q['assets']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.is_file()and p.name not in ('worker.py','request.json')};(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
ast.parse((D/'worker.py').read_text('utf8'),feature_version=(3,10))
launch=control_dispatch('12',q['base'],q['job_id'],D,memory=q['controller_memory_bytes'],wall=210000,transport_timeout=160,cpu_quota_percent=200)
v=dict(request=q,launch=launch);(T/'tl-physical-snapshot-native10-dispatch-20261202.json').write_text(json.dumps(v,indent=2)+'\n','utf8');print(json.dumps(dict(job_id=q['job_id'],launch=launch,expected_native_tests=10,expected_python_tests=4,maximum_output_GiB=20)))

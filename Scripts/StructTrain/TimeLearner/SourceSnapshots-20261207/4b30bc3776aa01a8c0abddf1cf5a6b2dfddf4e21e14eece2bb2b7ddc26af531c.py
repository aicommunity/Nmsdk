from pathlib import Path
import os,json,ast
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner')
p=R/'Core12RecognitionPrimary-20261203.json';d=json.loads(p.read_bytes());d['state']='failed_before_pack';d['actual_readback']=json.loads((T/'tl-core12-primary-archive-current-20261203.json').read_bytes());d['source_files_changed']=False;d['failure_reason']='source_identity_not_observable_from_archive_task_token';(R/'Core12RecognitionPrimary-20261203-a1.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
p=T/'tl-dispatch-core12-primary-archive-20261203.py';s=p.read_text('utf8');s=s.replace("job='win8-core12-recognition-primary-20261203'","job='win8-core12-recognition-primary-20261203-r2'")
s=s.replace("report['testsRun']==7","report['testsRun']==9")
ast.parse(s);p.write_text(s,'utf8')

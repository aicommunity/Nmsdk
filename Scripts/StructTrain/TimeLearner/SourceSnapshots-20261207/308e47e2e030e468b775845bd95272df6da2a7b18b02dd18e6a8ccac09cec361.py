from pathlib import Path
import json,os,subprocess
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
result=json.loads((T/'tl-geometry8-final-science-and-snapshot-build-20261202.json').read_bytes())['scientific_result'];verification=json.loads((T/'tl-geometry8-final-bindings-and-closure-20261202.json').read_bytes())
p=R/'Docs/StructTrain/TimeLearner/ElderGeometry8NativeEvaluation-20261202.json';assert not p.exists()
value=dict(kind='timelearner_geometry8_closed_native_evaluation_checkpoint',schema_version=1,UTC=verification['UTC'],source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),source_evidence='ElderGeometry8AuditedSource-20261202.json',result=result,file_bindings_and_closure=verification,new_Train=False,original_training_outcome='budget_exhausted',same_matrix=True,independent_holdout=False,full_primary_archive_published=False,independent_primary_reader_complete=False,all_pattern_time_figures_complete=False,whole_plan_complete=False)
p.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
print('saved scientific checkpoint',p.stat().st_size,'bytes')

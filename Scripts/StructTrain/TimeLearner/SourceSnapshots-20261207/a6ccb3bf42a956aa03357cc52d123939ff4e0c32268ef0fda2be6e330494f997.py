from pathlib import Path
import os,sys,json,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path[:0]=[str(T),str(R),str(T/'tl-document-plot-libs-py312-20261201')]
from tl_remote_api_20261130 import remote
from Scripts.StructTrain.TimeLearner.publications.plot_recorded_count_search import render
from Scripts.StructTrain.TimeLearner.runtime import file_record
s='''from pathlib import Path
import sys,json
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/publication-LT-67050207245b-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
S=B/'readbacks/Worker4-ClassicNs-AsymRm-C1nF-Cquarter-cold-pair-20261201';out=[]
for profile in ['asymrm_c1nf','tau_h0_cquarter']:
 P=S/profile/'train/native';p=P/'train_stopped_summary.json';assert p.stat().st_size<=64*1024**2;v=json.loads(p.read_bytes());h=v['historical_summary'];job=json.loads((P/'job.json').read_bytes());rows=h['candidates'];out.append(dict(kind='timelearner_actual_N0_recorded_search_profile',schema_version=1,profile_id=profile,normalization='N0',outcome=v['outcome'],reason=v['reason'],summary_source=file_record(p),job_source=file_record(P/'job.json'),recorded_candidates=len(rows),actual_terminal_parameters=v['parameters'],actual_terminal_model_revision=v['actual_model_revision'],terminal_fresh_all_input_verification=v['terminal_event']['fresh_all_input_verification'],candidate_rows=rows,declared_search=job['configuration']['search'],source_full_primary_catalogue='experiments/2026-12-01/Worker4-ClassicNs-AsymRm-Cpair-full-primary-audit-20261201.json',source_full_primary_catalogue_sha256='251a6674a5d280fd97f285f85c042cd700ca1e394afa02160c5c13c7a71f46b0',source_execution_reattested=False,source_training_reaudited=False,new_Native_calls=0))
print(json.dumps(out))
'''
values=remote('Worker4-Ns-current-search-illustrations-20261201','4',s,timeout=60)
P=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-01-revision7-preparation-a1');O=P/'Ns-training-inputs';assert not O.exists();O.mkdir();os.environ['MPLCONFIGDIR']=str(P/'mpl-config')
for v in values:
 p=O/(v['profile_id']+'.json');p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf8');report=render(p,P/('Ns-training-'+v['profile_id']));print(json.dumps(dict(profile=v['profile_id'],candidate_rows=v['recorded_candidates'],source=file_record(p),rendered_inputs=len(report['selected_contexts']),terminal_has_fresh_final=report['terminal_selection_fresh_all_input_verification'],full_physical_equivalence=report['full_physical_context_equivalence_attested'],local_artifact_generation=True,server_acceptance=False)))

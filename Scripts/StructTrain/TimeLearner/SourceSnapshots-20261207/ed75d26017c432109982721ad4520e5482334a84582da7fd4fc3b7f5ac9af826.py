from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import sys,json,hashlib
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/publication-LT-67050207245b-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
S=B/'readbacks/Worker4-ClassicNs-AsymRm-C1nF-Cquarter-cold-pair-20261201';out=[]
for profile in ['asymrm_c1nf','tau_h0_cquarter']:
 P=S/profile/'train/native';p=P/'train_stopped_summary.json';assert p.stat().st_size<=64*1024**2;summary=json.loads(p.read_bytes());h=summary['historical_summary'];job=json.loads((P/'job.json').read_bytes());scalar=lambda d:{k:v for k,v in d.items()if v is None or type(v)in [str,int,float,bool]};tail=h.get('candidates',[])[-2:];simple=[{k:v for k,v in row.items()if k in ['input_index','parameters','within_timing','within_amplitude','timing_low','timing_high','amplitude_residual','measurement_purpose','model_revision','model_epoch']}for row in tail];out.append(dict(profile=profile,summary_file=file_record(p),job_file=file_record(P/'job.json'),actual_summary_scalars=scalar(summary),historical_summary_scalars=scalar(h),historical_array_counts={k:len(v)for k,v in h.items()if type(v)is list},last_two_candidates=simple,search_configuration=job['configuration']['search'],declared_limits={k:job['configuration'][k]for k in ['maximum_model_seconds','maximum_wall_seconds','duration']},terminal_event_summary=scalar(summary['terminal_event'])))
print(json.dumps(out))
'''
v=remote('Worker4-Ns-training-limit-compact-20261201','4',s,timeout=60);print(json.dumps(v))

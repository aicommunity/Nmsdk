from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,datetime
B=Path('D:/Projects/TimeLearnerWorker');j='branch-ns-cpair-recognition-win8-20261201-r2';O=B/'jobs'/j;A=B/'source-report-cache-timing-4188fa7749db-20261201';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
cases={}
for role in ['asymrm_c1nf','tau_h0_cquarter']:
 P=O/(role+'-baseline');S=B/'jobs'/(j+'-'+role+'-conversion')/'native/model.json';model=json.loads(S.read_bytes());audit=audit_physical_model_data(model,frozen=True)
 proposal=P/'threshold-proposal.json';candidate=B/'jobs'/(j+'-'+role+'-threshold')/'native/model.json';c=json.loads(candidate.read_bytes());ca=audit_physical_model_data(c,frozen=True)
 cases[role]=dict(baseline_terminal=json.loads((P/'terminal.json').read_bytes()),parameters=model['parameters'],graph_audit=audit,baseline_model=file_record(S),proposal=json.loads(proposal.read_bytes()),proposal_file=file_record(proposal),candidate_model=file_record(candidate),candidate_effective_threshold=ca['effective_threshold'],model_revision=c['model_revision'])
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),cases=cases,source_training_outcomes_unchanged=True,full_spiking_Test_still_pending=True,new_Train=False)))
'''
v=remote('Win8-BranchNs-closed-baseline-readback-20261201','8',s,py='C:/Python313/python.exe -X utf8',timeout=60)
for role,x in v['cases'].items():print(role,json.dumps(dict(parameters=x['parameters'],candidate_threshold=x['candidate_effective_threshold'],proposal=x['proposal']),ensure_ascii=False))

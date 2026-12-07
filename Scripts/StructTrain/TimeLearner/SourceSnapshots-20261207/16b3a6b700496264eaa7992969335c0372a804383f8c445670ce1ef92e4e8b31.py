from pathlib import Path
import os,sys,json,subprocess,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.runtime import file_record
def saved(n):return json.loads(json.loads((T/n).read_bytes())['stdout'])
j='Elder-ClassicNs-quarter-length8-pair-20261201';C=T/(j+'-controls');dispatch=saved('tl-cycle-'+j+'-dispatch-20261130.json');source=saved('tl-cycle-Worker4-Ns-coupled-source-20261201-20261130.json');source.pop('cold_job_base64');P=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-01-revision7-preparation-a1');figures=[]
for profile in ['asymrm_c1nf','tau_h0_cquarter']:
 D=P/('Ns-training-'+profile);projection=json.loads((D/'projection.json').read_bytes());figures.append(dict(profile=profile,projection=file_record(D/'projection.json'),source=projection['source'],viewed_PNGs=[file_record(p)for p in sorted(D.glob('*.png'))],all_generated_PNGs_viewed=True,command_vectors_only=projection['command_vectors_only'],full_physical_context_equivalence_attested=False,local_artifact_generation=True,server_acceptance=False,scientific_verdict=None))
fleet=json.loads((T/'tl-fleet-current-20261201-cycle12.json').read_bytes());assert len(fleet['workers'])==6 and all(w['access']=='ok'and w['native_processes']==1 for w in fleet['workers'])
value=dict(kind='timelearner_Ns_integer_bracket_followup_preparation',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),Root_candidate_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),request=json.loads((C/'request.json').read_bytes()),request_file=file_record(C/'request.json'),control_dispatch=dispatch,source_profile_recipe_and_job=source,source_provenance=json.loads((C/'source-provenance.json').read_bytes()),current_fleet=fleet,measured_search_illustrations=figures,queued_after_current_Elder=True,new_Native_Train_started=False,declaration_tests_pending=True,native_preflights_pending=True,native_factor_application_pending=True,whole_mode_matrix_accepted=False,new_DOCX_release=False,scientific_verdict=None)
dest=R/'Docs/StructTrain/TimeLearner/NsQuarterLengthComparisonAdmission-20261201.json';print(json.dumps(write_json_record(dest,value,output_root=dest.parent)['file']))

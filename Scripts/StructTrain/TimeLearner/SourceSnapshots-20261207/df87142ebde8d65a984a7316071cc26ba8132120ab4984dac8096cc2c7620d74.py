from pathlib import Path
import os,sys,json,datetime,hashlib,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.runtime import file_record
def load(p):return json.loads(Path(p).read_bytes())
def control(job):
 C=T/(job+'-controls');return dict(control_commit=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip(),request_file=file_record(C/'request.json'),request=load(C/'request.json'))
probe=load(T/'tl-cycle-Worker4-preflight-kernel-cycle9-20261201-20261130.json');kernel=json.loads(probe['stdout']);preflight=control('Worker4-ClassicNs-quarter-frozen-cadence-preflight-20261201');campaign=control('classic-ns-tau-cquarter-cadence32-worker4-20261201');C=T/'classic-ns-tau-cquarter-cadence32-worker4-20261201-controls';campaign['template']=load(C/'campaign-template.json');fleet=load(T/'tl-fleet-current-20261201-cycle10.json');need=len(fleet['workers'])==6 and all(w['access']=='ok'for w in fleet['workers']);assert need
dest=R/'Docs/StructTrain/TimeLearner/ClassicNsCadenceAdmission-20261201.json';value=dict(kind='timelearner_Classic_Ns_frozen_cadence_queued_after_actual_preflight',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),preflight=preflight,campaign=campaign,observed_kernel_handles=kernel,fleet=fleet,actor_source_published_commit='67050207245b768f2d7e6d5c85417d837cfec77f',native_campaign_started=False,preparation_completed=False,declared_template_conditions=32,all32_conditions_must_be_committed_before_Native=True,no_new_Train=True,no_new_threshold_selection=True,five_other_native_runs_unchanged=True,whole_mode_matrix_accepted=False,scientific_verdict=None);print(json.dumps(write_json_record(dest,value,output_root=dest.parent)['file']))

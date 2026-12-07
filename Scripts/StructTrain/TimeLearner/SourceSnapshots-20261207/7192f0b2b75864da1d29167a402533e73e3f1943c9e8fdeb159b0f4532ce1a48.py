from pathlib import Path
import os,sys,json,datetime,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.runtime import file_record
def read(name):return json.loads((T/name).read_bytes())
def remote(name):return json.loads(read('tl-cycle-'+name+'-20261130.json')['stdout'])
gallery=remote('M40-gallery-and-embedded-audit-cycle7-20261201')
embedded=remote('Jump12-gallery-and-embedded-audit-cycle7-20261201')
qa=[];cache=Path('Y:/Nmsdk-StructTrainExpData/cache/timelearner/M40-Classic-Branch-new-negative-panels-16-gallery-20261201')
for family in ['classic-new-foils','branch-new-foils']:
 for relative in ['trial-0005-lt-decision/overview.png','trial-0005-lt-decision/measured-peak-00985-detail.png','trial-0005-lt-decision/positive-lobe-detail/measured-peak-00985-detail.png','trial-0004-lt-decision/overview.png','trial-0004-lt-decision/positive-lobe-detail/overview.png']:
  qa.append(dict(file=file_record(cache/family/relative),manual_reviewed=True,finding=('Target has one recorded event after last input; positive detail resolves threshold crossing, full recovery range remains available.'if'trial-0005'in relative else'Selected new foil remains below actual threshold; positive detail resolves multiple subthreshold maxima.'),all_16_observation_visual_QA_accepted=False))
controls=[]
for j in ['Jump12-portable-cadence-actor-91d2b4f25720-20261201','M40-portable-cadence-actor-91d2b4f25720-20261201','M40-portable-cadence-actor-ce8ec986e414-20261201','branch-rs-tau-cquarter-cadence32-jump12-20261201','classic-rs-tau-cquarter-cadence32-m40-20261201','Jump12-BranchRs-fourth-reset-pair-four-primary-20261201']:
 D=T/(j+'-controls');q=json.loads((D/'request.json').read_bytes());row=dict(job_id=j,control_commit=subprocess.check_output(['git','-C',str(D),'rev-parse','HEAD'],text=True).strip(),request=file_record(D/'request.json'),worker=file_record(D/'worker.py'))
 if(D/'campaign.json').is_file():row['campaign']=json.loads((D/'campaign.json').read_bytes())
 controls.append(row)
tests={}
for name in ['Jump12-portable-cadence-actor-91d2b4f25720-20261201','M40-portable-cadence-actor-91d2b4f25720-20261201']:
 tests[name]=remote(name+'-poll')
polls={name:remote(name+'-delivery-campaigns-cycle7-20261201')for name in ['M40','Jump12','Worker4','Elder']}
value=dict(kind='timelearner_goal_progress_frozen_cadence32',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),goal_scope_unchanged=True,previous_goal_turn_classification='verified_wait',previous_turn_evidence='Fleet probe confirmed four existing live Native processes; response timing was checked against recorded events and production scorer.',full_goal_complete=False,stages=dict(accepted=[0],partial=list(range(1,13))),gallery_and_timings=gallery,retained_embedded_measurement_audit=embedded,selected_visual_QA=qa,visual_scope=dict(images=10,distinct_observations=4,full_gallery_visual_QA_complete=False),cadence_source_preparation_gates=tests,controls=controls,latest_live_and_terminal_evidence=polls,additional_Classic_Ns_Cquarter_confirmation=remote('Worker4-tau-confirmation-target-current-cycle7b-20261201'),fleet=read('tl-fleet-current-20261201-cycle7.json'),M40_actual_OS_volume_admission=remote('M40-cadence-OS-volume-admission-cycle7-20261201'),scope_limits=['32 cadence conditions per model, not the full mode matrix or all permutations.','Fixed recognition model/threshold, no new training and no new threshold fitting.','Branch original Train outcome remains unknown after external timeout.','Embedded historical measurements do not certify terminal package or actual training completion.','Classic source training remains budget_exhausted; original post-observation process_error is retained.','Windowed target TP and pre-last-input events remain separate diagnostics.','Classic/Ns Cquarter confirmation is not yet a completed independent Test.','All numerical and integration gates execute on authorized servers. Heavy primary and figures remain external.'])
path=R/'Docs/StructTrain/TimeLearner/GoalProgress-20261201-FrozenCadence32.json'
print(write_json_record(path,value,output_root=R)['file'])

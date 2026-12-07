from pathlib import Path
import datetime,hashlib,json,os,subprocess
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner';P=Path('E:/Science-Repo/pulselib-physical-before-history')
old='0d001c5cd3d658bd96c6d49efc3bcda8d4fcfdb8';new='aff4a110f98ed760cedb5aa772f797137981eb60'
def git(*a):return subprocess.check_output(['git','-C',str(P),*a]).decode('utf8')
def load(p):return json.loads(Path(p).read_bytes())
def save(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
changed=git('diff','--name-only',old,new,'--','Core').splitlines();assert len(changed)==7
names=git('ls-tree','-r','--name-only',new,'--','Core').splitlines()
prefixes=('Core/TimeLearner/BoundedTraining','Core/TimeLearner/MeasuredSynapseCountSearch','Core/TimeLearner/MeasuredResistanceSearch',
 'Core/TimeLearner/FinalVerification','Core/TimeLearner/NativeModelEditor','Core/TimeLearner/NativeTrainingService','Core/NPulseNeuron.','Core/NPulseSynapse.')
records=[]
for path in names:
 if path.startswith(prefixes):
  a=git('rev-parse',old+':'+path).strip();b=git('rev-parse',new+':'+path).strip();assert a==b
  records.append(dict(path=path,old_blob=a,current_blob=b))
assert len(records)>=10
selection=load(D/'AlgorithmRequirementNativeSelection-20261202.json');closed=load(D/'AlgorithmRequirementNativeClosed-20261202.json')
ids=[i for v in selection['leaves'].values()for i in v['expected_test_ids']];assert len(ids)==len(set(ids))==836
proof=dict(kind='timelearner_completion_boundary_proposal_evidence',schema_version=1,
 UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),proposal_not_approved_plan_change=True,
 scope='Algorithm checks and lifecycle/transfer: points2/3 of the latest user-facing status.',
 source_review=dict(old_PulseLib=old,current_PulseLib=new,changed_Core_paths=changed,selected_unchanged_files=records,
  learner_diff_manually_reviewed='Only includes and physical snapshot sink in ExportNativeLearnedStateWithCapacitance; Build/Reset/Calculate unchanged by this diff.',
  unchanged_files_do_not_prove_all_changed_call_paths=True),
 existing_requirement_gate=dict(selected_unique_IDs=836,roles=selection['roles'],passed=closed['passed'],failed=closed['failed'],skipped=closed['skipped'],
  original_assertion_status=closed['original_assertion_status'],C0_followup='NativeTerminalC0FixtureAcceptance-20261202.json',
  not_relabelled_as_new_836_pass=True),
 source_reports=['NativeLifecycleStorageRoundtrip49-20261202.json','NativeCompatibilityClock16-20261202.json','PhysicalSnapshotNativeGate-20261202.json','ParameterizedNativeGates-20261126.ru.md'],
 contract_IDs=['A'+str(i)for i in range(1,9)]+['L'+str(i)for i in range(1,9)],
 per_contract_assertion_and_artifact_mapping_complete=False,remaining_test_IDs_not_yet_frozen=True,
 original_scope_not_reduced=True,whole_plan_complete=False,scientific_verdict=None)
save(D/'CompletionBoundaryProposal-20261202.json',proof)
decl=load(T/'tl-Worker4-Ns-balanced-short16-dispatch-20261202-r2.json')
save(D/'ClassicNsBalancedShort16Declared-20261202.json',dict(kind='timelearner_Classic_Ns_balanced_short16_declaration',schema_version=1,
 UTC=proof['UTC'],declaration=decl,gate_declaration=load(T/'tl-Worker4-Ns-balanced-gate36-dispatch-20261202.json'),
 gate_latest=load(T/'tl-Worker4-balanced-gate36-readback-20261202.json'),
 all_conditions_must_be_committed_before_Native=True,expected_conditions=16,expected_observations=128,
 model_revision=decl['request']['model_revision'],threshold=decl['request']['threshold'],new_Train=False,new_threshold_selection=False,
 output_budget_GiB=16,aggregate_memory_GiB=10,concurrency=1,
 reason_not_two='At full existing4+2 GiB child limits,2 cases with4 GiB controller need16 GiB plus3 GiB host spare; available RAM was about15 GiB.',
 scientific_result_pending=True,whole_mode_matrix_complete=False,scientific_verdict=None))
print(json.dumps(dict(unchanged_files_verified=len(records),changed_Core_files=len(changed),gate_IDs=836,contracts=16,proposal_only=True,science_declared=16)))

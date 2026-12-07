from pathlib import Path
import json,sys,hashlib,datetime,subprocess
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner';P=Path('E:/Science-Repo/pulselib-classic-stale-routing-20261204')
sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.property_drift import _source,_methods
rev='025652b1fbe94094edd2a44328c46ed02aeac9b9';catalog=json.loads((D/'PropertyCurrentSourceReview-20261204.json').read_bytes())['current_declared_catalog'];old=json.loads((D/'PropertyReview.json').read_bytes())['records'];index=json.loads((D/'PropertyConsumersCurrent-20261205.json').read_bytes());keys={(r['component'],r['name'])for r in old if r['contract']=='DiagnosticPropertyContracts.ru.md'};assert len(keys)==38
parsed={}
for line_number,line in enumerate((D/'DiagnosticPropertyContracts.ru.md').read_text('utf8').splitlines(),1):
 if line.startswith('|'):
  cells=[s.strip()for s in line.strip('|').split('|')]
  if len(cells)==3 and cells[0]in {n for c,n in keys}:parsed[cells[0]]=dict(line=line_number,meaning_and_units=cells[1],interpretation=cells[2])
assert len(parsed)==19
sources=[];methods=[]
for cls in ['NNeuronTimeLearner','NNeuronTimeLearnerBranch']:
 text,ref=_source(P,rev,'Core/'+cls+'.cpp');sources.append(ref);mm=_methods(text,cls)
 for name in ['ADefault','AReset','AAfterReset','ACalculate','UpdateNormTraces','ApplyNativeParametersWithCapacitance']:
  for body in mm[name]:methods.append(dict(component=cls,name=name,line=body['body_line'],sha256=hashlib.sha256(body['body'].encode('utf8')).hexdigest()))
for path in ['Core/TimeLearner/LegacyReadout.h','Core/TimeLearner/NativeModelOwner.h']:
 _,ref=_source(P,rev,path);sources.append(ref)
helper='Core/TimeLearner/LegacyReadout.h';prior='6cfcca0c7970a6f9a9381c9592cfbc8ffcbdea94';assert subprocess.check_output(['git','-C',str(P),'rev-parse',prior+':'+helper])==subprocess.check_output(['git','-C',str(P),'rev-parse',rev+':'+helper])
traces={'AmpDtTrace','TipSynapseResistanceTrace','ResistanceStatusTrace','NoImproveResistanceTrace','EffectiveGainTrace','DendriteLengthTrace','LastAbsDtTrace','StimulusIterTrace'}
bounds={'ResistanceMin','ResistanceMax','ResistanceMinRatio','ResistanceMinByInput','ResistanceMaxByInput','ResistanceMinRatioByInput'}
rows=[]
for c,n in sorted(keys):
 prop=next(p for p in catalog['properties']if p['component']==c and p['name']==n);use=next(p for p in index['properties']if p['component']==c and p['name']==n)
 if n in {'DendriteNeuronAmplitude','SomaNeuronAmplitude'}:role='legacy_sampled_or_iteration_amplitude';native='Native control returns before the legacy per-tick update; legacy AAfterReset publication is explicitly excluded for native ownership/recognition/version2/configured initialization. Retained values are not new completed observations.'
 elif n in traces:role='legacy_iteration_trace';native='A legacy regulator/history mirror, not a declared native timing/amplitude residual, trial identifier or final certificate. UpdateNormTraces dimensions and zero fallback do not establish measurement validity.'
 elif n in bounds:role='derived_domain_summary';native='Successful native edits with nonempty domain results mirror actual local bounds. Empty result does not promise refreshing the old public summary. Use the actual per-input domain assessment; scalar intersection is not required.'
 elif n=='Output':role='current_neuron_output';native='Native training/probe/recognition branches copy current Neuron.Output. The child determines shape; a sampled output is not the complete spike-event observation.'
 elif n=='TrainingPhase':role='compatibility_terminal_phase';native='Exact maps to legacy Done; other native terminal outcomes map to legacy Failed. Reset/phase cannot replace the typed outcome or scientific evaluation.'
 else:assert n=='TrainingFailureReason';role='legacy_failure_code';native='Classic/Branch numeric enums differ; native edit failure and training outcome/reason have separate authority. Zero is not a validity or Exact certificate.'
 rows.append(dict(component=c,name=n,type=prop['type'],registration_flags=prop['flags'],setter=prop['setter'],source_defaults=prop['default_mentions'],effective_after_build_or_load_default_attested=False,legacy_contract=parsed[n],current_direct_consumers=use['uses'],role=role,native_mode_interpretation=native,effective_experiment_factor=False,current_source_semantics_reviewed=True,individual_runtime_sweep_performed=False))
assert len(rows)==38 and {x['name']for x in rows}==set(parsed)
body=dict(kind='timelearner_current_diagnostic_property_source_reconciliation',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),pulse_commit=rev,rdk_commit='33e9b664306b49ad93d2fd7886c249f1026407fa',properties=rows,sources=sources,reviewed_methods=methods,transitive_helpers_reviewed=['LegacyReadout.h','NativeModelOwner.h'],legacy_reset_helper_identical_to_tested_prior=dict(commit=prior,path=helper,blob=subprocess.check_output(['git','-C',str(P),'rev-parse',rev+':'+helper],text=True).strip()),historical_runtime_evidence=[dict(document='LoadedLearnerReadout.ru.md',scope='accepted loaded legacy graph/readout normal and ASan; original numerical source and limits retained'),dict(document='HotLearnerReset.ru.md',scope='accepted legacy warm reset; no native-controller telemetry or new classification claim'),dict(document='HotXmlReset.ru.md',scope='accepted actual Load/Init/Reset warm/replay, original source and case set retained')],source_semantics_reviewed_own_properties=38,source_semantics_reviewed_shared_names=19,existing_runtime_results_not_repeated=True,complete_public_watcher_connected_property_matrix=False,all_property_runtime_acceptance=False,whole_stage1_accepted=False,whole_plan_complete=False,new_Native_calls=0,new_scientific_Train=False)
(D/'DiagnosticPropertyCurrentReconciliation-20261205.json').write_bytes((json.dumps(body,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
print('Recorded current38-property diagnostic semantics and explicit native/legacy limits; no runtime matrix closure claim.')

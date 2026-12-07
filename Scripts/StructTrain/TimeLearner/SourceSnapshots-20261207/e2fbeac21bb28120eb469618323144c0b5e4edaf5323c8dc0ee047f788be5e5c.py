from pathlib import Path
import os,sys,json,subprocess,hashlib,re,xml.etree.ElementTree as ET,datetime
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary').resolve();V=R/'Docs/StructTrain/TimeLearner';sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.property_drift import _methods,_hash
P=Path('E:/Science-Repo/pulselib-capacitance-acceptance');B=Path('E:/Science-Repo/nmsdk-bin-integrate-20261205')
pulse='cbf76fbe077a7003dccf72b142d7136721fa1afb';binsha='1c1464e248f8744e858bd66df0be99e39969fd65';root='ec90f3bceeab6baef646b67207bfa9fbe95f0771'
sources=[]
def get(repo,commit,path,name):
 raw=subprocess.check_output(['git','-C',str(repo),'show',commit+':'+path]);sources.append(dict(repository=name,commit=commit,path=path,blob=subprocess.check_output(['git','-C',str(repo),'rev-parse',commit+':'+path],text=True).strip(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()));return raw
rows=[]
for name in ['Model_00.xml','Parameters_00.xml']:
 path='Configs/SpikeSamples/StructTrain/SelectivityPhaseA/EXP00_baseline/Train/'+name
 tree=ET.fromstring(get(B,binsha,path,'Bin'));learner=tree.find('.//NeuronTimeLearner');assert learner is not None
 fields={k:(learner.find('./Parameters/'+k).text or'').strip()for k in('NormalizationMode','InputPattern','NumInputDendrite','DendriteLength','TipSynapseResistance','SynapseResistanceBase','SyncTolerance','IsNeedToTrain')}
 assert fields['NormalizationMode']=='1'and fields['NumInputDendrite']=='4'and fields['IsNeedToTrain']=='0'
 values=[float(s)for s in fields['InputPattern'].replace('\\n',' ').split()];assert values==[.01,.08,.16,.24]
 rows.append(dict(file=name,learner_class=learner.attrib.get('Class'),parameters=fields,parsed_training_pattern=values,normalization_mode=1))
cpp=get(P,pulse,'Core/NNeuronTimeLearner.cpp','PulseLib').decode('utf-8-sig');header=get(P,pulse,'Core/NNeuronTimeLearner.h','PulseLib').decode('utf-8-sig')
assert re.search(r'kNormParametric\s*=\s*1\s*;',header)
methods=_methods(cpp,'NNeuronTimeLearner');review=[]
for name in ['IsParametricNormalization','ChangeSynapseStatus','ChangeSynapseResistanceStatus','ComputeDampedTipResistance']:
 assert len(methods[name])==1;m=methods[name][0];review.append(dict(method=name,line=m['line'],body_sha256=_hash(m['body'])))
assert'NormalizationMode.GetData() == kNormParametric'in methods['IsParametricNormalization'][0]['body']
assert'ChangeSynapseResistanceStatus(num)'in methods['ChangeSynapseStatus'][0]['body']
rs=methods['ChangeSynapseResistanceStatus'][0]['body'];assert'InitialSomaPotential[num] - MaxIterSomaAmp[num]'in rs and'num == NumInputDendrite - 1'in rs
for name in ['HistoricalAugustReplay.ru.md','HistoricalAugustColdStart.ru.md','AlgorithmDescriptionEvidenceReview-20261122.json']:
 get(R,root,'Docs/StructTrain/TimeLearner/'+name,'root')
result=dict(kind='timelearner_historical_PhaseA_algorithm_identity',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),qualifying_example_id='classic-phasea-saved6of8',previous_review='AlgorithmDescriptionEvidenceReview-20261122.json',previous_normalization='unknown until original effective configuration reviewed',confirmed_topology='Classic',confirmed_normalization='Rs',historical_enum_label='N1',historical_NormalizationMode=1,historical_root='de02a3809395dd0bbd11e2ba792bfc04a51c89f3',historical_PulseLib=pulse,historical_Bin=binsha,sources=sources,original_Train_config_layers=rows,reviewed_historical_methods=review,saved_Train_directory_is_not_a_cold_start=True,saved_need0_is_not_V2_convergence=True,historical_amplitude_error_expression='InitialSomaPotential[i] - MaxIterSomaAmp[i]',last_input_is_excluded_from_Rs_tuning=True,current_V2_implementation_or_measurement_equivalence_claimed=False,existing_saved_replay_and_native_cold_retrain_have_separate_evidence=True,original_manual_4of8_to6of8_preserved=True,new_Native_calls=0,new_Train=0,new_scientific_measurement=False,issued_reports_and_older_review_snapshot_modified=False,remaining_for_next_scientific_edition=['Describe the confirmed historical geometry-plus-Rs method as its own implementation variant, without importing V2 measurement/search guarantees.','Complete the full qualifying-family/mathematical review before setting the v7 family inventory acceptance flag.'],whole_plan_complete=False)
write_json_record(V/'HistoricalPhaseAAlgorithmIdentity-20261205.json',result,output_root=V.resolve())
print(json.dumps(dict(normalization='Rs',historical_enum=1,config_layers_verified=2,source_blobs=len(sources),new_Native_calls=0)))

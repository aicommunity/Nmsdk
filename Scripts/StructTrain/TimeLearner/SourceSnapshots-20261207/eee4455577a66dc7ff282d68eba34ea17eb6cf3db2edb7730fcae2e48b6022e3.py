from pathlib import Path
import os,sys,json,subprocess,hashlib,datetime
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary').resolve();V=R/'Docs/StructTrain/TimeLearner';T=Path(os.environ['TEMP']).resolve()
sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
SNAPSHOT='f6e337f104a5b1f5b1ad97f9efc454299b40d569'
sources={}
def get(name):
    rel='Docs/StructTrain/TimeLearner/'+name
    raw=subprocess.check_output(['git','-C',str(R),'show',SNAPSHOT+':'+rel])
    blob=subprocess.check_output(['git','-C',str(R),'rev-parse',SNAPSHOT+':'+rel],text=True).strip()
    if name not in sources:sources[name]=dict(repository='root',commit=SNAPSHOT,path=rel,blob=blob,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    return json.loads(raw)if name.endswith('.json')else raw.decode('utf8')
def count4(d):
    c={k:d[k]for k in('TP','FP','FN','TN')}
    assert all(type(v)is int and v>=0 for v in c.values())and c['TP']+c['FN']==1 and c['FP']+c['TN']==7
    return c
decl=get('FinalScientificMatrixComposition-20261204.json');assert len(decl['existing_blocks'])==12 and len(decl['remaining_cold_case_slots'])==10
blocks=[]
def block(ID,refs,interpretation,status='covered_in_declared_scope'):
    assert ID in [b['id']for b in decl['existing_blocks']]
    for ref in refs:get(ref)
    blocks.append(dict(id=ID,status=status,evidence_documents=refs,scope_interpretation=interpretation,new_Native_required_for_this_declared_block=False))
core=get('Core12IndependentReader-20261203.json');expected={t+'-'+n+'-'+p for t in('Classic','Branch')for n in('Ns','Rs')for p in('Gen','PSI25','PSI10')}
assert len(core['frozen_Test_summary'])==12 and {r['case_id']for r in core['frozen_Test_summary']}==expected
assert core['numerical_observations_checked']==192 and core['all_24_phase_counts_match']and core['actual_event_timing_checked']
for row in core['frozen_Test_summary']:count4(row['counts'])
assert get('Base12NsOriginalTrainEvidenceAccepted-20261205.json')['original_Train_members_verified']==6158
assert get('Core12GalleryDeclaration-20261203.json')['state']=='all12_generation2_galleries_published_selected_QA_passed'
block('S-BASE12',['Core12IndependentReader-20261203.json','Core12GalleryDeclaration-20261203.json','Base12NsOriginalTrainEvidenceAccepted-20261205.json','Base12RsThreeOriginalTrainArchiveAccepted-20261205.json'],
      'Exactly12 original condition IDs;192 independent recognition observations and all-pattern galleries. Late six-Ns and three-Rs full-history credit is separate from Test. Original stopped/ambiguous outcomes and early target events remain unchanged.')
profiles=get('ScientificProfilePairsEvidenceCredit-20261203.json');assert len(profiles['cases'])==8
assert {(r['topology'],r['normalization'],r['profile'])for r in profiles['cases']}=={(t,n,p)for t in('Classic','Branch')for n in('Ns','Rs')for p in('asymrm_c1nf','tau_h0_cquarter')}
for row in profiles['cases']:count4(row['counts'])
block('S-PROFILES8',['ScientificProfilePairsEvidenceCredit-20261203.json','ClassicRsAsymExisting24VisualAccepted-20261205.json','ClassicRsCpairFull8227IndependentAccepted-20261205.json','ClassicNsProfilePairSelectedVisualQA-20261203.json','BranchNsProfilePairSelectedVisualQA-20261203.json','BranchRsProfilePairSelectedVisualQA-20261204.json'],
      'All8 retained conditions credited. The later Classic/Rs Asym24 receipt and full8227 Train audit supersede pending lookup markers in the original profile registry. Two Branch/Rs TN1 results remain valid negative examples, not qualifying working examples.')
inh=get('InhibitionFrozenRecognitionResults-20261203.json');assert inh['completed_models']==20 and len(inh['cases'])==20 and inh['all_threshold_candidates_confirmed_by_real_Native']
routing=get('LegacyGrowthFrozenInhibitionAcceptance-20261204.json');assert routing['accepted_cases']==8 and routing['all_primary_bytes_restored']and len(routing['cases'])==8
assert all(r['independent_inhibitory_waveform_recording']for r in routing['cases'])
block('S-INHIB20',['InhibitionFrozenRecognitionResults-20261203.json','FiniteInhibitionTrainClosureAndReadbacks-20261203.json','Inhibition32IndependentReaderAndFigures-20261203.json','Inhibition40IndependentReaderAndFigures-20261203.json','Actual80IndependentReadersAndFigures-20261203.json','LegacyGrowthFrozenInhibitionAcceptance-20261204.json'],
      '20 actual Train/Test models,160 Test observations. Required routing followup is the accepted frozen schema4 eight-case corpus; failed mutable schema3 remains preserved and is not promoted by its original JUnit. Actual eight-case acceptance is functional, not a new scientific Train.')
legacy=get('MatchedEightPhysicalSnapshotResults-20261204.json');assert len(legacy['rows'])==8 and legacy['complete_Test_observations']==64 and legacy['missing_Classic_native_Train_histories']==2
for r in legacy['rows']:count4(r['Test_counts'])
block('S-LEGACY8',['MatchedEightPhysicalSnapshotResults-20261204.json','MatchedPrimaryReadbackCloseout-20261204.ru.md','MatchedClassicNsNativeIndependentVisualAcceptance-20261204.json','MatchedClassicRsNativeIndependentVisualAcceptance-20261204.json','MatchedBranchNsLegacyIndependentVisualAcceptance-20261204.json','MatchedBranchNsNativeIndependentVisualAcceptance-20261204.json','MatchedBranchRsLegacyIndependentVisualAcceptance-20261204.json','MatchedBranchRsNativeIndependentVisualAcceptance-20261204.json'],
      'All8 actual diagnostic source graphs evaluated; missing full histories of2 Classic native runs and active Branch legacy input isolation are explicit. No completed-training ranking, automatic unmuting or replacement of old histories by corrected runs.',status='covered_with_preserved_source_limitations')
block('S-CORRECTED2',['CorrectedClassicLegacyTrainClosed-20261204.json','CorrectedClassicNsIndependentVisualAcceptance-20261204.json','CorrectedClassicRsIndependentVisualAcceptance-20261204.json'],
      'Corrected Classic Ns/Rs are separate attempts with their own24-observation independent corpora and chosen figures. Need=true/legacy_uncertified does not become convergence. They do not repair provenance of the earlier2 runs.')
cns=get('CNsOriginalPairIndependentVisualAccepted-20261205.json');assert cns['original_Train_Test_members_verified']==15981 and cns['complete_observations_independently_audited']==48 and cns['declared_CNs_archive_and_selected_visual_gap_closed']
block('S-CNS',['CNsOriginalPairIndependentVisualAccepted-20261205.json','CapacitanceModeAdmission-20261130.ru.md','RsCapacitanceExistingScientificCredit-20261204.json'],
      'Ns optional C-Off controls and2 declared C-On sources have retained honest outcomes. Late C-On independent receipt covers15981 original Train/Test files,48 observations and all16 Test Soma/LT bindings. C-On declaration alone does not establish a nonzero applied C edit or causal benefit.')
block('S-CRS',['RsCapacitanceExistingScientificCredit-20261204.json','BranchRsCOnOriginalLoadedBytesAccepted-20261205.json','BranchRsCOnSDKPublicationAccepted-20261205.json'],
      'Original C-On/Off sources remain distinct; C-On diagnostic tests do not become learned-result evidence when final graph equals initial. Classic C-Off timeout/provenance_missing has no final model and no fictitious Test. Branch late112 loaded-file bindings and SDK closure are credited separately.',status='covered_with_preserved_technical_negatives')
clock=get('RetainedFast3ClockSlotsClosed-20261205.json');assert set(clock['retained_2k_evaluation_slots_resolved'])=={'S-FREQ-Classic-Rs-2000','S-FREQ-Branch-Rs-2000'} and clock['remaining_retained_2k_evaluation_or_gallery_work']==[]
block('S-CLOCK',['RetainedFast3ClockSlotsClosed-20261205.json','RetainedFast3FrequencyFullAudit-20261203.json'],
      'Both retained2k sources have actual48-phase observations and Soma/LT galleries; no unsupported C-On source alias. Classic20k evaluated, Branch20k bad_alloc has no final model. Frequency causality and successful learning are not inferred.',status='covered_with_preserved_technical_negatives')
assert get('ClassicRsShort16ReaderGallery-20261203.json')['state']=='independent_reader_and_gallery_published_selected_QA_passed'
assert get('ClassicRsLong16IndependentReader-20261202.json')['complete_conditions']==16
assert get('ClassicNs32IndependentReader-20261202.json')['complete_conditions']==32
assert get('BranchNs32IndependentReaderAccepted-20261203.json')['original_conditions']==32
block('S-ORDER-ITI',['ClassicRsShort16ReaderGallery-20261203.json','ClassicRsLong16IndependentReader-20261202.json','BranchRsBalancedShort16IndependentReader-20261202.json','BranchRsBalancedLong16IndependentReader-20261202.json','ClassicNs32IndependentReader-20261202.json','ClassicNs48IndependentReader-20261202.json','BranchNs32IndependentReaderAccepted-20261203.json','BranchNs32ScientificGallery-20261203.json','ActualCadenceSpacing-20261201.json','FrozenIndependentEvidenceCredit-20261203.json'],
      'Existing frozen models cover reset/continuous, every target position and declared short/long cadence; Rs balanced orders also cover declared immediate predecessors. Cyclic shifts are not all permutations. Existing independent-foil controls are bound only to their source model. Preliminary Classic/Rs cyclic32 summary is excluded from final robustness proof; balanced16+16 corpora supply the required evidence without retraining.')
block('S-POSTTUNE',['PostTuneNativeModeAcceptance-20261130.ru.md','ReviewedContractCoverage-20261202.json'],
      'All5 implemented modes, commit/rollback/cancel/recovery have4 actual completed M2 sources and48 independently read transactions. M4 stopped sources are diagnostic, not eligible for ordinary completed-training finalization. No manufactured Exact, unsupported M4 PostTune scientific outcome or required new successful M4 Train.')
block('S-AUTO-V2',['ReviewedContractCoverage-20261202.json','ConfiguredNativeController.validation.json','ConfiguredPropertyReview-20261203.json'],
      'Actual Build/Init configured2 cases ClassicN0/ClassicN1/BranchN0/BranchN1 are functional evidence. Long API-source cases whose property is ControllerVersion1 retain that declaration; no relabelling.')
assert get('FiniteAlgorithmLifecycleRemainder-20261203.json')['original_A1_A8_L1_L8_contracts_complete']
assert get('MixedInhibitionCrossPlatformChecks-20261203.json')['H1_accepted']
block('S-FUNC',['FiniteAlgorithmLifecycleRemainder-20261203.json','ReviewedContractCoverage-20261202.json','MixedInhibitionCrossPlatformChecks-20261203.json','NeuronBuildModeCoverageAccepted-20261205.json','LegacyLifecycleBoolAccepted-20261205.json'],
      'All16 A/L mechanism contracts plus H1 and later addressed neuron scalar/legacy-bool fixes credited in their tested scopes. Source dimension controls include actual M>4; they are not new scientific-duration research or proof of arbitrary multirate.')
assert {b['id']for b in blocks}=={b['id']for b in decl['existing_blocks']}and len(blocks)==12
extra=get('FinalScientificAdditionalProfiles-20261205.json');assert extra['closed_native_cold_conditions']==10 and extra['all10_independent_primary_and_visual_acceptance_complete']
aliases={'SymInhC1e9':'SymInhC1e9','AsymRmC1e9-LtExc0.3nF-Inh0.4nF':'AsymRmC1e9LtExc3e10Inh4e10','Fast3-C0.25nF-D2ms':'Fast3'}
lookup={(r['topology'],r['amplitude_control'],aliases[r['profile']]):r for r in extra['rows']};assert len(lookup)==10
slots=[]
for s in decl['remaining_cold_case_slots']:
    r=lookup.pop((s['topology'],s['normalization'],s['profile']));assert r['native_Test_completed']and r['independent24_and_figures_accepted']and r['selected_visual_QA_accepted']
    source=r['source'];actual=R/source['path'];raw=actual.read_bytes();assert len(raw)==source['bytes']and hashlib.sha256(raw).hexdigest()==source['sha256']
    get(Path(source['path']).name)
    slots.append(dict(declared_id=s['id'],actual_result_id=r['id'],counts=count4(r['counts']),target_lags_from_final_input_ms=r['target_lags_from_final_input_ms'],source_acceptance=Path(source['path']).name,diagnostic_snapshot=(r['id']=='Classic-Ns-Fast3'),no_Exact_claimed=not r['training_certificate_Exact_attested']))
assert not lookup and len(slots)==10
P=Path('E:/Science-Repo/pulselib-capacitance-acceptance');pulse='70198e9f477c8ca178d2d496da3ba71e240f6556'
code=[]
for path in ['Core/TimeLearner/NativeLiveFinalization.h','Core/TimeLearner/NativePostTuneBoundary.h']:
    raw=subprocess.check_output(['git','-C',str(P),'show',pulse+':'+path]);code.append(dict(repository='PulseLib',commit=pulse,path=path,blob=subprocess.check_output(['git','-C',str(P),'rev-parse',pulse+':'+path],text=True).strip(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
live=subprocess.check_output(['git','-C',str(P),'show',pulse+':Core/TimeLearner/NativeLiveFinalization.h']).decode()
assert 'training_has_no_completed_certificate'in live and 'stopped_diagnostic'in live
subprocess.run(['git','-C',str(P),'merge-base','--is-ancestor',routing['production_PulseLib_commit'],pulse],check=True)
result=dict(kind='timelearner_finite_scientific_matrix_final_credit',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_root=SNAPSHOT,composition='FinalScientificMatrixComposition-20261204.json',existing_blocks=blocks,existing_block_count=12,cold_slot_count=10,cold_slots=slots,retained_evaluation_slots_resolved=2,additional_cold_complete_histories=9,additional_cold_interrupted_history_diagnostic_snapshots=1,sources=list(sources.values()),reviewed_current_code=code,all_selected_source_Git_blobs_verified=True,final_fixed_matrix_execution_and_evidence_credit_complete=True,all_scientific_results_successful=False,aggregate_independent_Train_count=None,blocks_overlap_and_are_not_additive=True,all_physical_profile_causal_effects_proven=False,all_orders_and_ITIs_covered=False,new_Native_calls=0,new_Train=0,new_scientific_measurement=False,requires_new_Cartesian_campaign=False,full_original_stage11_accepted=False,whole_plan_complete=False,remaining_outside_fixed_matrix=['Final original0-12 requirement-to-evidence acceptance, including historical replay/initial-condition provenance and parameter interactions.','Final mathematical/mode/family and GOST acceptance of both DOCX, external reproducible release and published Git closure.'],preliminary_Classic_Rs_cyclic32_qualification=dict(source='ClassicRsQuarterCadence32Complete-20261202.json',full_raw_independent_primary_reread_complete=False,used_for_final_robustness_acceptance=False,independent_balanced_short16_and_long16_sources_used_instead=True))
get('ClassicRsQuarterCadence32Complete-20261202.json');result['sources']=list(sources.values())
write_json_record(V/'FinalScientificMatrixCredit-20261205.json',result,output_root=V.resolve())
print(json.dumps(dict(existing_blocks=12,cold_slots=10,retained_slots=2,pinned_sources=len(sources),new_Native_calls=0,whole_plan_complete=False)))

"""One exact portable readiness21 engineering gate; no scientific classifier claim."""
import copy
from pathlib import Path, PureWindowsPath

ROOT='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
BUNDLE_PRODUCER='43cad54766f8b73a145c70b4623736d01dd714cb'
PAYLOAD_PRODUCER='ab92c207037ad6cb9b34869aea2ce2c52c709204'
NODE='RYZEN7-5825U'
KIND='axone_windows_portable_readiness21_native_gate'
SCOPE='windows_portable_readiness21_v1'
RECIPE=dict(bytes=9793,sha256='0bf360db4ecfe8dcb89e31d193fd238fc85e4a33d70e51be532edcd96f0407eb')
INDEX=dict(bytes=1503,sha256='d53e919de12b2df69d23c0ae45cf2c534d6ede6e6e827435209ec7b46c3452f2')
WALL=86400
MEMORY=PRIMARY=8*1024**3
SUITE='AxoneArborInterleavedTrainingCheck.'
TESTS=tuple(SUITE+name for name in (
    'DifferentManagedPacketsAreSelectedBeforeSessionInitialization',
    'DifferentLocalPacketsAreSelectedBeforeSessionInitialization',
    'DifferentMixedPacketsAreSelectedBeforeSessionInitialization',
    'AForeignPacketBeforeStartIsRejectedBeforeControllerAttachment',
    'TwoManagedRecipientsUseTheirDifferentCompletePackets',
    'FourManagedRecipientsKeepEveryOriginalReferenceFamily',
    'EightManagedRecipientsRetainOnePhysicalArbor',
    'SixteenManagedRecipientsKeepTheirOriginalBudgets',
    'TwoLocalRecipientsAlternateDifferentWholePackets',
    'FourLocalRecipientsKeepTheirFractionalState',
    'EightLocalRecipientsReachJointPassiveReadout',
    'SixteenLocalRecipientsRetainAllPhysicalReceivers',
    'ReceiverDrivenFeedbackNeedsNoTeacherRoster',
    'ManagedAndLocalAlgorithmsShareOneClosedStepSchedule',
    'APreparedOrOpenTrainingWindowCannotCrossTheFinalBarrier',
    'PartialInterruptionKeepsTheActualPhysicsAndClosesOwnHelpers',
    'AForeignMatrixWriteCannotBeAdmittedAsAnOwnedPacketSelection',
    'NativeDatasetRebuildRestoresReadinessWithoutResettingPhysicalPeers',
    'OwnedPacketSelectionRebuildsSourceAndPreservesPeersBeforeAnyPresentation',
    'ForeignUnreadyPacketIsRejectedWithoutNativeRebuild',
    'ForeignReceiverUninitializationIsNeverRepairedByPacketSelection'))


def need(value,reason):
    if not value:raise ValueError('portable_readiness21_native_'+reason)


def recipe(value):
    need(value.get('kind')=='axone_interleaved_packet_readiness_runtime_contract' and value.get('schema_version')==1,'recipe_kind')
    need(value.get('runtime_execution_allowed') is True and value.get('compiled_root_commit')==ROOT,'recipe_origin')
    need(value.get('expected_test_ids')==list(TESTS),'exact_unsplit_twenty_one')
    need(value.get('maximum_wall_seconds')==WALL and value.get('maximum_memory_bytes')==MEMORY and
         value.get('maximum_expected_primary_bytes')==PRIMARY,'original_limits')
    need(value.get('ordinary_pulse_source') is True and value.get('whole_packet_on_every_branch') is True,'ordinary_whole_packet')
    need(value.get('interleaving_unit')=='safe_algorithm_step' and value.get('strict_window_round_robin_verified') is False,'interleaving_scope')
    need(value.get('artifact_admission_required') is True and value.get('source_subtree_reset_only_after_owned_packet_write') is True and
         value.get('foreign_readiness_not_repaired') is True,'owned_source_readiness')
    need(value.get('old_native17_repeated') is False and value.get('old_native195_repeated') is False and
         value.get('old_native216_repeated') is False and value.get('full_P8_completed') is False and
         value.get('independent_Cal_Test_required') is True,'separate_new_engineering_gate')
    return list(TESTS)


def remap_runtime(template,*,sdk,runtime,compiler,file_record,producer_record,policy_record,git_directory):
    """Change deployment paths while proving every compiled file is unchanged."""
    sdk,runtime,compiler=map(Path,(sdk,runtime,compiler))
    need(template['schema_version']==2 and template['source_closure']['root']['head']==ROOT,'template_origin')
    manifest=copy.deepcopy(template);origin=PureWindowsPath(template['executable']['path']).parent
    def actual(old,path):
        value=file_record(path)
        need({key:value[key] for key in ('sha256','size')}=={key:old[key] for key in ('sha256','size')},'compiled_file_changed')
        return value
    def deployed(old):
        relative=PureWindowsPath(old['path']).relative_to(origin)
        need(not relative.is_absolute() and '..' not in relative.parts,'runtime_path_escape')
        return actual(old,runtime.joinpath(*relative.parts))
    manifest['windows_source_root']=str(sdk)
    manifest['executable']=deployed(template['executable']);manifest['app_ini']=deployed(template['app_ini'])
    manifest['resolved_libraries']=[deployed(row) for row in template['resolved_libraries']]
    manifest['compiler']=actual(template['compiler'],compiler)
    backend=file_record(sdk/'Scripts/StructTrain/TimeLearner/windows_process.py')
    need({key:backend[key] for key in ('sha256','size')}=={key:template['windows_backend'][key] for key in ('sha256','size')},'compiled_backend_changed')
    manifest['windows_backend']=backend;manifest['loaded_process_files']=None
    manifest['compiled_origin_compiler']=copy.deepcopy(template['compiler'])
    manifest['compiled_origin_build_flags']=copy.deepcopy(template['build_flags'])
    manifest['compiler_provenance_copy_only']=True
    manifest['build_flags'].update(role='axon_portable_readiness21_engineering',windows_backend_sha256=backend['sha256'],
        axon_supervisor_sha256=producer_record['sha256'],portable_policy_sha256=policy_record['sha256'],original_recipe_sha256=RECIPE['sha256'])
    manifest['loader_environment']=dict(PATH=str(runtime)+';'+str(git_directory)+r';C:\Windows\System32',QT_PLUGIN_PATH=None,QT_QPA_PLATFORM='offscreen')
    return manifest


def claim(value):
    need(type(INDEX) is dict and INDEX.get('bytes',0)>0,'bundle_index_not_published')
    need(value.get('kind')=='axone_first_portable_readiness21_claim' and value.get('schema_version')==1,'claim_kind')
    need(value.get('compiled_root_commit')==ROOT and value.get('execution_node')==NODE,'claim_origin')
    need(value.get('expected_test_ids')==list(TESTS) and value.get('selected_test_id') is None,'claim_exact_twenty_one')
    need(value.get('maximum_wall_seconds')==WALL and value.get('maximum_memory_bytes')==MEMORY and value.get('maximum_primary_bytes')==PRIMARY,'claim_limits')
    need(value.get('original_recipe_record')==RECIPE and value.get('bundle_index_record')==INDEX,'claim_inputs')
    need(value.get('automatic_native_retry_allowed') is False,'claim_retry')
    return True


def terminal(value):
    need(type(INDEX) is dict and INDEX.get('bytes',0)>0,'bundle_index_not_published')
    need(value.get('kind')==KIND and value.get('schema_version')==1,'terminal_kind')
    need(value.get('compiled_root_commit')==ROOT and value.get('source_commit')==ROOT and value.get('execution_node')==NODE,'terminal_origin')
    need(value.get('execution_scope')==SCOPE and value.get('models_requested') is True and
         (value.get('models_executed') is None or type(value.get('models_executed')) is bool),'terminal_models')
    need(value.get('scientific_matrix_executed') is False and value.get('classification_evaluated') is False,'terminal_scientific_scope')
    need(value.get('expected_cases')==21 and value.get('selected_test_id') is None and value.get('partition')=='all','terminal_twenty_one')
    need(value.get('original_recipe_record')==RECIPE and value.get('bundle_index_record')==INDEX,'terminal_inputs')
    need(type(value.get('complete')) is bool and type(value.get('native_checks_passed')) is bool and
         (value['complete'] or bool(value.get('error'))),'terminal_state')
    if value['native_checks_passed']:
        need(value['complete'] and value['models_executed'] is True and value.get('gate',{}).get('validity')=='valid' and
             value['gate'].get('assertion_status')=='passed','terminal_pass')
    return True

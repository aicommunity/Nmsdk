"""Bind the actual completed node357 staging, not an imaginary successful331."""
from pathlib import PureWindowsPath
from portable_recovered_bundle_admission import natural

ROOT='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
PRODUCER='4f406c47b4eb167c6390427c8ff59139b62bb513'
INDEX=dict(bytes=1503,sha256='d53e919de12b2df69d23c0ae45cf2c534d6ede6e6e827435209ec7b46c3452f2')
PROOF=r'C:\Projects\nmsdk-axone-control\readiness21-node357-stage-01\verification.json'
OWNER=r'C:\Projects\nmsdk-axone-control\readiness21-node357-owner-01\result.json'
HEADS={
    'Bin':'e079fc8d44b29ae2434548ba9eafe65a06f2b8a9',
    'Libraries/Nmsdk-MotionControlLib':'85e4494e8596b0998feebff7da2f8d421a6df66f',
    'Libraries/Nmsdk-PulseLib':'a4ea9b145a6b2c2e69aa45d251c915b26b06f4b4',
    'Libraries/Rdk-BasicLib':'2927cad5a7456b301217b7abb228f12c9a359ea9',
    'Libraries/Rdk-CvBasicLib':'c471297811367abd348c6258bdaeaf8e1a40c7bd',
    'Libraries/Rdk-HardwareLib':'de40b008e990105856726e01230dde19f42a90a9',
    'Rdk':'d59225a760d62de3ebb5843a0355e8130d6d0dc0'}


def need(condition, reason):
    if not condition:raise ValueError('readiness21_stage_admission_'+reason)


def validate(stage, owner, proof_record):
    need(stage.get('kind')=='axone_portable_readiness357_node_staging' and
         owner.get('kind')=='axone_portable_readiness357_node_stage_owner','actual357_kind')
    need(stage.get('finished') is True and stage.get('complete') is True and
         owner.get('finished') is True and owner.get('complete') is True,'actual357_complete')
    natural(owner['owned_job'])
    reference=owner['verification']
    need(PureWindowsPath(reference['path'])==PureWindowsPath(PROOF) and
         {k:reference[k] for k in ('bytes','sha256')}==proof_record,'actual357_proof_binding')
    need(stage.get('producer_root')==PRODUCER and stage.get('compiled_root')==ROOT and
         stage.get('bundle_index_producer_root')=='43cad54766f8b73a145c70b4623736d01dd714cb' and
         stage.get('payload_producer_root')=='ab92c207037ad6cb9b34869aea2ce2c52c709204' and
         stage.get('index_record')==INDEX,'exact_schema2_inputs')
    need(stage.get('complete_functional_inventory_verified') is True and
         stage.get('copied_files')==113762 and stage.get('copied_bytes')==1471023110 and
         stage.get('runtime_files')==23,'full_staged_inventory')
    for key in ('all_four_previous_axonal_sdks_unchanged','only_new_private_index_stat_caches_refreshed',
                'stage_is_not_native_admission'):
        need(stage.get(key) is True,'required_'+key)
    for key in ('models_executed','compiler_executed','native21_started','full_P8_accepted',
                'original_g09_promoted','own_or_user_drive_changed','scientific_numeric_equivalence_attested'):
        need(stage.get(key) is False,'unpromoted_'+key)
    closure=stage['source_closure']
    need(set(closure)==set(HEADS)|{'root'} and closure['root']==dict(head=ROOT,status=''),'exact_sdk_closure')
    for module, head in HEADS.items():
        need(closure[module]==dict(head=head,recorded_gitlink=head,status=''),'exact_module_'+module)
    need(PureWindowsPath(stage['source_path'])==PureWindowsPath(r'C:\Projects\nmsdk-axone-sdks\686dbaf1') and
         PureWindowsPath(stage['runtime_path'])==PureWindowsPath(r'C:\Projects\nmsdk-axone-runtimes\686dbaf1-readiness21-n14-01'),
         'actual_node_paths')
    provenance=stage['recovered_bundle_provenance']
    need(provenance==dict(index_writer_root='43cad54766f8b73a145c70b4623736d01dd714cb',
         payload_producer_root='ab92c207037ad6cb9b34869aea2ce2c52c709204',index_schema_version=2,
         independent_closed_payload_verified=True,original_preparation_complete=False,
         original_failure_reclassified=False,native_execution_admitted=False,full_P8_accepted=False),
         'preserved_recovery_provenance')
    return closure

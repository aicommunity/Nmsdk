"""Audit one actual P1 group member from complete CSV, including negative conduction."""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import traceback

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.AxoneTimeLearner import conduction_execution as x
from Scripts.StructTrain.AxoneTimeLearner import conduction_envelope_audit as audit
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import write,record

def reference(data,seal,profile_input,canonical):
    h=x.h
    ap=data/'Seals/node-recovery-9a6b648b-01-analysis-01/pointer.archive.json'
    np=data/'Seals/node-recovery-9a6b648b-01/pointer.archive.json'
    a=h.verified_pointer(data,ap,seal,False);n=h.verified_pointer(data,np,seal,True)
    result_path=h.member(data,a['attempt_relative'])/'result.json';result=h.read(result_path)
    h.need(a['manifest']['sha256']==profile_input['source_analysis_manifest_sha256'] and
        h.sha(result_path.read_bytes())==profile_input['source_analysis_result_sha256'] and
        result['analysis_complete'] is True and result['nonfactor_physics_unchanged'] is True and
        n['manifest']['sha256']==result['source_archive_manifest_sha256'],'conduction_reference_recovery_binding')
    gate=h.member(data,n['attempt_relative'])
    h.need(h.read(gate/'result.json')['source_commit']==profile_input['source_model_commit'],'conduction_reference_source')
    profile=profile_input['selected_profile']
    rows=[v for v in result['rows'] if v['frequency_hz']==20000 and v['gap_ms']==2 and
        v['capacity_f']==profile['capacity_f'] and v['lt_time_constant_s']==profile['lt_time_constant_s']]
    h.need(len(rows)==1,'conduction_reference_unique_selected_node')
    model=h.read(gate/'native-gate/native/AxoneRecoveryDiagnostic'/(rows[0]['id']+'.json'))['axon_identity_before']
    h.need(model['valid'] is True and model['sha256']==rows[0]['model_sha256']==canonical(model['model']),
        'conduction_reference_model_identity')
    return model,dict(analysis_pointer=record(ap),native_pointer=record(np),model_sha256=model['sha256'])

def run(a):
    c=x.context(a);h=x.h;r=x.r;out=a.output.resolve()
    h.need(out.is_relative_to(c.data/'Experiments') and not out.exists(),'conduction_audit_fresh_output')
    out.mkdir();result=dict(kind='axone_conduction_operating_envelope_analysis',schema_version=1,analysis_complete=False,
        producer_sha256=h.sha(Path(__file__).read_bytes()),condition_id=a.condition_id,source_commit=a.root_commit,
        model_executed=False,learning_performed=False,classification_evaluated=False,full_P1_accepted=False)
    try:
        x.claim(c,a.root_commit);x.verify_group(c,a.native_group_pointer,a.root_commit,case_id=a.condition_id)
        native=x.verified_native(c,c.data/'Seals'/c.attempt/'pointer.archive.json',a.root_commit)
        dependencies=[h.SCRIPTS+n for n in ('conduction_envelope_audit.py','Analyze-Server15Conduction.py',
            'Analyze-Server15Factory.py','Analyze-Server15RecoveryFollowup.py')]+['Scripts/StructTrain/TimeLearner/model_identity.py']
        h.need(all(n in native['declared'] for n in dependencies),'conduction_audit_dependencies_undeclared')
        helper=h.load('envelope_trace_helper',c.source/dependencies[1]);events=h.load('envelope_event_helper',c.source/dependencies[2])
        physics=h.load('envelope_physics_helper',c.source/dependencies[3])
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
        profile_path=c.source/c.original['profile_input_record']['workspace_path'];profile_input=h.read(profile_path)
        model,ref=reference(c.data,c.seal,profile_input,canonical_model_sha256)
        folder=native['gate']/'native-gate/native/AxoneBurstDiagnostic';case=c.original
        h.need({p.name for p in folder.iterdir()}=={case['id']+'.json',case['id']+'.csv'},'conduction_audit_exact_artifacts')
        mp=folder/(case['id']+'.json');cp=mp.with_suffix('.csv');metadata=h.read(mp)
        h.need(metadata['followup_capacity_f']==profile_input['selected_profile']['capacity_f'] and
            metadata['followup_lt_time_constant_s']==profile_input['selected_profile']['lt_time_constant_s'] and
            metadata['followup_profile_input_sha256']==h.sha(profile_path.read_bytes()),'conduction_audit_effective_profile')
        expected=dict(family=case['family'],cold_repeat_group=case['cold_repeat_group'],cold_repeat_index=case['cold_repeat_index'],
            declared_delay_s=case['delay_s'],independent_random_trial=False,physiological_distance_assigned=False)
        h.need(metadata['operating_envelope']==expected,'conduction_audit_repeat_metadata')
        row=audit.diagnostic(case,metadata,cp,helper,events,canonical_model_sha256,profile_input['selected_profile'],model,physics.node_physics)
        row.update(cold_repeat_group=case['cold_repeat_group'],cold_repeat_index=case['cold_repeat_index'],family=case['family'],
            csv_sha256=h.sha(cp.read_bytes()),metadata_sha256=h.sha(mp.read_bytes()))
        # Re-read native and group archives after the complete CSV analysis.
        x.verified_native(c,native['pointer_path'],a.root_commit)
        x.verify_group(c,a.native_group_pointer,a.root_commit,case_id=a.condition_id)
        result.update(analysis_complete=True,row=row,native_manifest_sha256=native['pointer']['manifest']['sha256'],
            native_pointer=record(native['pointer_path']),group_pointer=record(a.native_group_pointer),reference=ref,
            dependencies={n:h.sha((c.source/n).read_bytes()) for n in dependencies},
            temporal_association_is_causal_identity=False)
    except Exception:result['error']=traceback.format_exc()
    write(out/'result.json',result);return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source-root','data-root','native-group-pointer','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--condition-id',required=True)
    v=run(p.parse_args());print(json.dumps({k:v.get(k) for k in ('analysis_complete','condition_id','error')}))
    return 0 if v['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())

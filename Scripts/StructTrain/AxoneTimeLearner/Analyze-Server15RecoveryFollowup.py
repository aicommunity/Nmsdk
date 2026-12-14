"""Validate selected-profile chain traces and every node's physics against sealed recovery evidence."""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import traceback

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
def module(path,expected,name):
    require(sha(path)==expected,'analysis_dependency_changed')
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value

def verify_pointer(adapter,args,path):
    adapter.verify(argparse.Namespace(data_root=args.data_root,archive_id=args.archive_id,verify_pointer=path,
                                     maximum_bytes=4*1024**3,maximum_files=20000))
    return read(path)

def normalized_node(node,path):
    value=copy.deepcopy(node);value['path']=path
    del value['frequency_hz'];del value['parameters']['TimeStep']
    if path=='$':del value['parameters']['LTZoneClassName']
    if path=='$.LTZone':value['class']='declared_followup_ltzone'
    return value

def node_physics(identity,reference,count):
    expected={node['path']:normalized_node(node,node['path']) for node in reference['model']['nodes']}
    nodes=identity['model']['nodes']
    def bindings(model,prefix):
        result=[]
        for binding in model['bindings']:
            target=binding['target']
            if not (target.startswith(prefix+':') or target.startswith(prefix+'.')) or target==prefix+':Input':continue
            value=dict(binding);value['target']='$'+target[len(prefix):]
            require(value['source'].startswith(prefix+':') or value['source'].startswith(prefix+'.'),
                    'followup_unexpected_external_node_binding')
            value['source']='$'+value['source'][len(prefix):]
            result.append(json.dumps(value,sort_keys=True,separators=(',',':')))
        return sorted(result)
    expected_bindings=bindings(reference['model'],'$')
    for i in range(1,count+1):
        prefix=f'$.Segment{i}'
        actual={('$'+node['path'][len(prefix):]):normalized_node(node,'$'+node['path'][len(prefix):])
                for node in nodes if node['path']==prefix or node['path'].startswith(prefix+'.')}
        require(actual==expected,'followup_node_physics_differs_from_selected_recovery:'+str(i))
        require(bindings(identity['model'],prefix)==expected_bindings,'followup_internal_node_wiring_mismatch:'+str(i))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','recovery-analysis-pointer','recovery-gate-pointer','archive-adapter','conduction-helper','event-helper','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','conduction-helper-sha256','event-helper-sha256'):
        parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    adapter=module(args.archive_adapter,args.archive_adapter_sha256,'axon_followup_archive')
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_followup_analysis_output_required')
    output.mkdir(parents=True,exist_ok=False)
    result={'kind':'axone_recovery_followup_analysis','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
            'producer_sha256':sha(Path(__file__)),'archive_id':args.archive_id,'model_executed':False,'training':False,
            'full_P1_accepted':False,'carrier_selected':False}
    try:
        pointer=verify_pointer(adapter,args,args.gate_pointer);status=pointer['status']
        require(status['role']=='native' and status['validity']=='valid' and status['process_closure']=='bound_windows_job_closed' and
                status['process_evidence']['runtime_provenance']=='loaded_files_captured' and
                status['process_evidence']['cooperative_capture']=='completed','valid_captured_followup_gate_required')
        gate=(data/pointer['attempt_relative']).resolve(strict=True)
        verdict=read(gate/'result.json');protocol=read(gate/'source-protocol.json');runtime=read(gate/'runtime.json')
        declared_counts={'axone_recovery_followup_burst_contract':72,'axone_recovery_alternative_screen_contract':12,
                         'axone_recovery_alternative_confirmation_contract':60,
                         'axone_recovery_convergence_contract':18}
        require(protocol['kind'] in declared_counts and protocol['schema_version']==1 and
                verdict['expected_cases']==len(protocol['cases'])==declared_counts[protocol['kind']],'full_declared_followup_inventory_required')
        source=Path(runtime['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
        closure=source_closure(source);require(closure==runtime['source_closure'],'source_closure_changed')
        profile_path=source/protocol['profile_input'];profile_input=read(profile_path);profile=profile_input['selected_profile']
        require(profile_input['selection_available'] is True and profile==protocol['selected_profile'],'followup_profile_input_changed')
        analysis_pointer=verify_pointer(adapter,args,args.recovery_analysis_pointer)
        require(analysis_pointer['manifest']['sha256']==profile_input['source_analysis_manifest_sha256'] and
                analysis_pointer['status']['analysis_complete'] is True,'followup_recovery_analysis_mismatch')
        recovery_analysis_path=data/analysis_pointer['attempt_relative']/'result.json';recovery_analysis=read(recovery_analysis_path)
        require(sha(recovery_analysis_path)==profile_input['source_analysis_result_sha256'] and
                recovery_analysis['analysis_complete'] is True and recovery_analysis['nonfactor_physics_unchanged'] is True,
                'followup_recovery_analysis_not_verified')
        recovery_pointer=verify_pointer(adapter,args,args.recovery_gate_pointer)
        require(recovery_pointer['manifest']['sha256']==recovery_analysis['source_archive_manifest_sha256'],'followup_recovery_gate_mismatch')
        recovery_gate=data/recovery_pointer['attempt_relative'];recovery_verdict=read(recovery_gate/'result.json')
        require(recovery_verdict['source_commit']==profile_input['source_model_commit'],'followup_recovery_source_mismatch')
        selected_row=next(row for row in recovery_analysis['rows'] if row['frequency_hz']==20000 and row['gap_ms']==2 and
                          row['capacity_f']==profile['capacity_f'] and row['lt_time_constant_s']==profile['lt_time_constant_s'])
        recovery_metadata=read(recovery_gate/'native-gate/native/AxoneRecoveryDiagnostic'/(selected_row['id']+'.json'))
        reference=recovery_metadata['axon_identity_before']
        require(reference['valid'] is True and reference['sha256']==selected_row['model_sha256']==canonical_model_sha256(reference['model']),
                'unverified_followup_reference_physics')
        helpers=module(args.conduction_helper,args.conduction_helper_sha256,'axon_followup_shared_conduction')
        events=module(args.event_helper,args.event_helper_sha256,'axon_followup_shared_events')
        desired={'Threshold':profile['threshold'],'ThresholdOff':profile['threshold_off'],'PulseAmplitude':profile['pulse_amplitude'],
                 'TimeConstant':profile['lt_time_constant_s'],'UseLTZIntegtation':profile['UseLTZIntegtation'],'UseSpikeStabilizer':profile['UseSpikeStabilizer']}
        folder=gate/'native-gate/native/AxoneBurstDiagnostic';failed=set(verdict['gate']['inventory']['failed_test_ids'])
        require({p.stem for p in folder.glob('*.json')}=={case['id'] for case in protocol['cases']} and
                {p.stem for p in folder.glob('*.csv')}=={case['id'] for case in protocol['cases']},'followup_artifact_inventory_mismatch')
        rows=[]
        for case in protocol['cases']:
            try:
                metadata=read(folder/(case['id']+'.json'))
                require(metadata['followup_capacity_f']==profile['capacity_f'] and
                        metadata['followup_lt_time_constant_s']==profile['lt_time_constant_s'] and
                        metadata['followup_profile_input_sha256']==sha(profile_path),'followup_effective_profile_input_mismatch')
                row=helpers.burst(case,metadata,folder/(case['id']+'.csv'),events,canonical_model_sha256,desired)
                node_physics(metadata['axon_identity_before'],reference,case['segments'])
                row['all_node_physics_match_selected_recovery']=True
                row['native_assertions_passed']=case['expected_test_id'] not in failed
                if not row['native_assertions_passed']:row.update(capture_valid=False,reason='native_case_assertion_failure')
            except (ValueError,RuntimeError,OSError,KeyError,TypeError,IndexError) as error:
                row={'id':case['id'],'capture_valid':False,'reason':str(error)}
            rows.append(row)
        require(source_closure(source)==closure,'analysis_changed_source_files')
        result.update(protocol_id=protocol['protocol_id'],source_commit=verdict['source_commit'],source_archive_manifest_sha256=pointer['manifest']['sha256'],rows=rows,
                      analysis_complete=all(row['capture_valid'] for row in rows),failed_native_test_ids=sorted(failed),
                      profile_input_sha256=sha(profile_path),reference_node_model_sha256=reference['sha256'],
                      recovery_analysis_manifest_sha256=analysis_pointer['manifest']['sha256'],
                      recovery_gate_manifest_sha256=recovery_pointer['manifest']['sha256'],
                      dependency_sha256={name:getattr(args,name+'_sha256') for name in ('archive_adapter','conduction_helper','event_helper')},
                      physics_comparison_exclusions=['node path prefix','frequency_hz and TimeStep; clocks checked separately','LTZone image name; complete effective class parameters compared'],
                      claim_scope='All recorded source and segment events, ordered temporal associations, and complete typed per-node physics matched to the selected isolated node. Not a causal assignment, learning or final P1 acceptance.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    write(output/'result.json',result)
    print(json.dumps({'analysis_complete':result['analysis_complete'],'cases':len(result.get('rows',[])),
                      'invalid':[row['id'] for row in result.get('rows',[]) if not row['capture_valid']],'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())

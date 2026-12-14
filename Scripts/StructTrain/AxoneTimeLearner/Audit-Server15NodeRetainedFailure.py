"""Read the original failed P1 payload without promoting its missing process result."""
from __future__ import annotations
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import xml.etree.ElementTree as ET

DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\2afbe214')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
CASE='historical_grid_chain_f40000_n3_span100_d0ms_r2'
ATTEMPT='p1n-2afbe214-425-01'
GROUP='p1-node-b042'


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def read(path):return json.loads(Path(path).read_bytes())
def need(value,reason):
    if not value:raise RuntimeError(reason)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--archive-adapter',type=Path,required=True);a=p.parse_args()
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','retained_p1_reader_server15')
    sys.dont_write_bytecode=True;os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','')
    folder=DATA/'Experiments'/('p1-node-2afbe214-'+GROUP+'-01');own=folder/'producer'
    group=read(DATA/'Dispatch/P1/node-envelope-v1'/GROUP/'group.json')
    for r in group['producer_records']:
        published=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',group['producer_root_commit']+':'+r['workspace_path']],creationflags=0x08000000)
        need((own/Path(r['workspace_path']).name).read_bytes().replace(b'\r\n',b'\n')==published,
            'retained_p1_original_actor_not_published')
    sys.path[:0]=[str(own),str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
    import node_conduction_execution as x
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
    from Scripts.StructTrain.AxoneTimeLearner import conduction_envelope_audit as audit
    from Scripts.StructTrain.AxoneTimeLearner import conduction_primary_claim as claims
    seal=load('retained_p1_seal',a.archive_adapter);seal.root_identity(DATA,x.ARCHIVE)
    out=a.output.resolve();need(not out.exists() and out.is_relative_to(DATA/'Experiments'),'retained_p1_reader_fresh_output');out.mkdir()
    result=dict(kind='axone_node_conduction_retained_failure_analysis',schema_version=1,analysis_complete=False,
        case_id=CASE,attempt_id=ATTEMPT,models_executed=False,learning_performed=False,
        original_native_failure_promoted=False,native_execution_attested=False,native_capture_validity='unknown',
        native_process_returncode=None,native_process_times_reconstructed=False,original_inputs_after_reconstructed=False)
    try:
        closure=source_closure(SDK);need(closure['root']['head']==x.ROOT,'retained_p1_compiled_source_changed')
        analysis=read(DATA/'Experiments/p1-node-b042-analysis-01/result.json')
        need(analysis['analysis_complete'] is False and len(analysis['rows'])==9 and
            len(analysis['failed_cases'])==1 and analysis['failed_cases'][0]['case_id']==CASE,
            'retained_p1_original_negative_reader_changed')
        gp=Path(analysis['group_pointer'])
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id=x.ARCHIVE,
            verify_pointer=gp,maximum_bytes=4*1024**3,maximum_files=30000))
        execution=read(folder/'result.json');native=DATA/'NativeChecks'/ATTEMPT
        need(execution['complete'] is False and execution['all_owned_worker_jobs_closed'] is True and
            execution['archive_drive']['released'] is True and x.common.files(native)==execution['native_copies'][CASE]['files'],
            'retained_p1_original_consolidation_changed')
        terminal=read(native/'result.json');process=native/'native-gate/process'
        need(terminal['complete'] is False and terminal['native_checks_passed'] is False and
            'incomplete_windows_job_membership' in terminal['error'] and not (process/'result.json').exists(),
            'retained_p1_original_missing_process_result_changed')
        outer=execution['group_result']['workers'][CASE]
        need(outer['all_processes_closed'] is True and outer['returncode']==1 and
            not outer['descendants_terminated'],'retained_p1_outer_job_closure')
        registry=folder/'registry';need(x.common.files(registry)==execution['registry_capture']['files'],'retained_p1_registry_changed')
        state=read(registry/'groups'/execution['group_id']/'state.json')
        need(state['state']=='closed' and state['closure']['mode']=='owned_jobs_closed' and
            len(state['closure']['jobs'])==10 and all(v['pids']==[] for v in state['closure']['jobs']),
            'retained_p1_group_kernel_not_empty')
        owned=read(process/'owned-process.json');ready=read(process/'capture-ready.json');ack=read(process/'capture-ack.json')
        need(ready==dict(kind='native_runtime_capture_ready',schema_version=2,pid=owned['pid'],creation_filetime=owned['creation_filetime']) and
            ack==dict(ready,kind='native_runtime_capture_ack') and (process/'boundary-loaded-files.json').is_file(),
            'retained_p1_original_capture_boundary_identity')
        slot=next(r for r in group['slots'] if r['case_id']==CASE)
        config,binding=x.scientific_binding(DATA,x.reference(DATA,slot['scientific_binding']),group=group,case_id=CASE,attempt_id=ATTEMPT)
        primary=config['primary_identity'];claim=claims.existing(Path(config['permanent_claim_directory']),config['source_condition'],
            primary['production_library_trees'],primary['producer_cpp_sha256'],x.ROOT,ATTEMPT)
        need(x.record(claim)==binding['central_claim_authority']['record'],'retained_p1_central_claim_changed')
        tests=list(ET.parse(native/'native-gate/native.xml').iter('testcase'))
        need(len(tests)==1 and tests[0].get('classname')+'.'+tests[0].get('name')==config['selected_test_id'] and
            tests[0].get('status')=='run' and tests[0].get('result')=='completed' and
            not list(tests[0].iter('failure')) and not list(tests[0].iter('skipped')),'retained_p1_xml_not_passed')
        original=config['source_condition'];profile_path=SDK/original['profile_input_record']['workspace_path'];profile=read(profile_path)
        parent=load('retained_p1_reference',SDK/(x.SCRIPTS+'Analyze-Server15ConductionEnvelope.py'))
        helper=load('retained_p1_trace',SDK/(x.SCRIPTS+'Analyze-Server15Conduction.py'))
        events=load('retained_p1_events',SDK/(x.SCRIPTS+'Analyze-Server15Factory.py'))
        physics=load('retained_p1_physics',SDK/(x.SCRIPTS+'Analyze-Server15RecoveryFollowup.py'))
        model,_=parent.reference(DATA,seal,profile,canonical)
        artifacts=native/'native-gate/native/AxoneBurstDiagnostic';metadata=read(artifacts/(CASE+'.json'))
        need({p.name for p in artifacts.iterdir()}=={CASE+'.json',CASE+'.csv'} and
            metadata['followup_profile_input_sha256']==x.record(profile_path)['sha256'],'retained_p1_artifact_or_profile_changed')
        payload=audit.diagnostic(original,metadata,artifacts/(CASE+'.csv'),helper,events,canonical,
            profile['selected_profile'],model,physics.node_physics)
        payload.update(capture_valid=False,native_capture_validity='unknown',waveform_consistency_valid=True)
        need(source_closure(SDK)==closure and x.common.files(native)==execution['native_copies'][CASE]['files'],
            'retained_p1_inputs_changed_during_read')
        result.update(analysis_complete=True,waveform_consistency_valid=True,payload=payload,
            original_native_result=file_record(native/'result.json'),csv=file_record(artifacts/(CASE+'.csv')),
            native_xml=file_record(native/'native-gate/native.xml'),group_pointer=file_record(gp),
            source_closure=closure,outer_owned_job=outer,
            scope='Complete retained waveform consistency only; missing original Native exit/capture finalization remains unknown.')
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('payload','source_closure','outer_owned_job')}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())

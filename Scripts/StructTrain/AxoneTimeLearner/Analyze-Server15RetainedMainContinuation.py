"""Independently read one captured new tail and its explicitly uncertain old prefix."""
import argparse,contextlib,hashlib,importlib.util,io,json,os,socket,sys,traceback
from pathlib import Path
from types import SimpleNamespace
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');ROOT='63e99adf89d52de7105113ad8878ad35d3f44142'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/';BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\63e99adf')
def read(p):return json.loads(Path(p).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def record(p):
    raw=Path(p).read_bytes();return dict(path=str(p),bytes=len(raw),sha256=sha(raw))
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def need(v,reason):
    if not v:raise ValueError('retained_main_reader_'+reason)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('native-pointer','archive-adapter','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--archive-adapter-sha256',required=True);a=p.parse_args()
    need(socket.gethostname().upper()=='AQUA3060'and os.name=='nt','authority_required')
    out=a.output.resolve();need(out.parent==DATA/'Experiments'and not out.exists(),'fresh_reader_output');out.mkdir()
    sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK));sys.path.insert(0,str(Path(__file__).resolve().parent))
    os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
    result=dict(kind='axone_retained_main_continuation_analysis',schema_version=1,analysis_complete=False,model_executed=False,
        new_native_execution_verified=False,original_native_execution_verified=False,composite_native_execution_verified=False,
        classifier_accepted=False,diagnostic_evaluation=True,original_runtime_uncertainty_preserved=True,scientific_verdict=None)
    def save():(out/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    save()
    try:
        need(sha(a.archive_adapter.read_bytes())==a.archive_adapter_sha256,'declared_archive_adapter')
        seal=load('retained_reader_seal',a.archive_adapter);seal.root_identity(DATA,'7d37d9df-beda-4bdd-9cc2-7068e364f154')
        def verify(path):
            with contextlib.redirect_stdout(io.StringIO()):seal.verify(SimpleNamespace(data_root=DATA,
                archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=path,maximum_bytes=64*1024**3,maximum_files=1000000))
            return read(path)
        pointer=verify(a.native_pointer);status=pointer['status'];e=status['process_evidence']
        need(status['role']=='native'and status['native_checks_passed']is True and status['validity']=='valid'and
            status['process_closure']=='bound_windows_job_closed'and e['runtime_provenance']=='loaded_files_captured'and e['cooperative_capture']=='completed','new_captured_closed_native')
        gate=DATA/pointer['attempt_relative'];v=read(gate/'result.json');process=read(gate/'native-gate/process/result.json');rt=read(gate/'runtime.json')
        need(v['kind']=='axone_retained_main_native_result'and v['compiled_root_commit']==ROOT and v['expected_cases']==1 and
            v['complete']is True and process['execution']=='completed'and process['validity']=='valid'and process['returncode']==0 and
            process['all_processes_closed']is True and process['descendants_terminated']is False,'one_real_successful_tail_process')
        case=v['case_id'];expected='P6Retained/AxoneRetainedMainEvaluation.ImportsFrozenPostCalModelAndMeasuresOnlyMissingWindows/'+case
        need(v['selected_test_id']==expected and rt['source_closure']['root']['head']==ROOT,'exact_compiled_recorder')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        before=source_closure(SDK);need(before==rt['source_closure']and all(v['status']==''for v in before.values()),'unchanged_compiled_source')
        recipe=read(gate/'source-protocol.json');need(recipe['expected_test_ids']==[expected]and recipe['compiled_root_commit']==ROOT,'exact_execution_recipe')
        for r in recipe['source_records']:
            raw=(SDK/r['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
            need(len(raw)==r['canonical_lf_bytes']and sha(raw)==r['canonical_lf_sha256'],'source_record_changed')
        index=read(SDK/(BASE+'P6/retained-main-continuation-v1/index.json'))
        declarations={Path(r['workspace_path']).stem:r for r in index['configurations']};need(case in declarations,'declared_case')
        r=declarations[case];raw=(SDK/r['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==r['canonical_lf_bytes']and sha(raw)==r['canonical_lf_sha256'],'exact_condition');condition=json.loads(raw)
        partial_path=DATA/condition['partial_analysis_result']['data_relative_path']
        need({k:record(partial_path)[k]for k in('bytes','sha256')}=={k:condition['partial_analysis_result'][k]for k in('bytes','sha256')},'original_partial_result')
        partial=read(partial_path);partial_pointer=DATA/condition['partial_analysis_pointer']['archive_relative'];verify(partial_pointer)
        native_original=DATA/condition['original_native_pointer']['archive_relative'];original_pointer=verify(native_original)
        need(original_pointer['status']['native_checks_passed']is False and sha(native_original.read_bytes())==partial['native_pointer_sha256'],'original_failure_preserved')
        codec=load('retained_samples_codec',SDK/SCRIPTS/'Analyze-Server15CanonicalStudy.py')
        audit=load('retained_new_frames',Path(__file__).with_name('retained_main_window_audit.py'))
        def original_payload(r):
            path=DATA/r['data_relative_path'];return codec.payload(path.parent,dict(r,path=path.name))
        lock=json.loads(original_payload(condition['pre_test_lock']))
        original_record=condition['original_configuration_record'];original=read(SDK/original_record['workspace_path'])
        corpus_record=original['corpus_record'];corpus=read(SDK/corpus_record['workspace_path'])
        folder=gate/'native-gate/native/AxoneRetainedMainEvaluation'/case;study=read(folder/'study.json')
        original_folder=DATA/'NativeChecks'/partial['attempt_id']/'native-gate/native/AxoneMainEvaluation'/case
        trials=set()
        for window in partial['derived_window_ledger']:
            observation=json.loads(codec.payload(original_folder,window['observation']))
            trials.add((observation['run_id'],observation['trial_id']))
        def progress(n,total):
            result.update(progress_new_windows=n,expected_new_windows=total)
            if n==1 or n%10==0 or n==total:save()
        frames=audit.audit(folder,study,condition,partial,corpus,lock,codec,canonical,trials,progress)
        # XML plus the native gate binds the real selected C++ case, not a
        # similarly named primary directory or another process's capture.
        import xml.etree.ElementTree as ET
        tree=ET.parse(gate/'native-gate/native.xml');cases=list(tree.iter('testcase'))
        need(len(cases)==1 and cases[0].get('classname')+'.'+cases[0].get('name')==expected and
            not list(tree.iter('failure'))and not list(tree.iter('skipped')),'actual_native_xml')
        verify(a.native_pointer);verify(partial_pointer);verify(native_original);need(source_closure(SDK)==before,'reader_changed_inputs')
        result.update(analysis_complete=True,new_native_execution_verified=True,case_id=case,**frames,
            native_pointer=record(a.native_pointer),partial_pointer=record(partial_pointer),original_native_pointer=record(native_original),
            source_commit=ROOT,producer_sha256=sha(Path(__file__).read_bytes()),reader_module_sha256=sha(Path(audit.__file__).read_bytes()))
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;save();return 0 if result['analysis_complete']else 1
if __name__=='__main__':raise SystemExit(main())

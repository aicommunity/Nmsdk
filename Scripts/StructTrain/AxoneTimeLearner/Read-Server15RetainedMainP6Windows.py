"""Read an original failed P6 prefix. Never instantiate or execute a model."""
import argparse,contextlib,hashlib,importlib.util,io,json,os,socket,sys,traceback
from pathlib import Path
from types import SimpleNamespace

CTL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
ROOT='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'

def read(p):return json.loads(Path(p).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def load(name,p):
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ordinal',type=int,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();assert os.name=='nt' and socket.gethostname().upper()=='AQUA3060' and 0<=a.ordinal<10
    out=a.output.resolve();assert out.parent==DATA/'Experiments' and not out.exists();out.mkdir()
    state=dict(kind='axone_retained_partial_main_evaluation_analysis',schema_version=1,analysis_complete=False,
        model_executed=False,new_training=False,new_calibration=False,native_execution_verified=False,
        complete_test_attested=False,classification_attested=False,original_failure_preserved=True,
        producer_sha256=sha(Path(__file__).read_bytes()),progress_windows=0)
    def save():(out/'result.json').write_text(json.dumps(state,indent=2,allow_nan=False)+'\n')
    save()
    try:
        sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK));sys.path.insert(0,str(SDK/SCRIPTS))
        os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
        inventory_module=load('retained_inventory',SDK/SCRIPTS/'Read-Server15MainP6FirstGroupFailure.py') if (SDK/SCRIPTS/'Read-Server15MainP6FirstGroupFailure.py').exists() else load('retained_inventory',Path(__file__).with_name('Read-Server15MainP6FirstGroupFailure.py'))
        partial=load('partial_prefix',Path(__file__).with_name('partial_main_evaluation_audit.py'))
        codec=load('retained_codec',SDK/SCRIPTS/'Analyze-Server15CanonicalStudy.py')
        checker=load('retained_checker',SDK/SCRIPTS/'main_evaluation_audit.py')
        seal=load('retained_seal',SDK/SCRIPTS/'Seal-Server15Attempt.py')
        from Scripts.StructTrain.AxoneTimeLearner import run_main_evaluation_pipeline as pipeline
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        inventory_path=CTL/'main-p6-first-group-inventory-223-02/result.json';inventory=read(inventory_path)
        assert inventory['complete'] and inventory['conditions']==10 and inventory['all_native_jobs_closed']
        original=inventory['cases'][a.ordinal];case=original['case_id'];attempt=original['attempt_id']
        pointer=DATA/'Seals'/attempt/'pointer.archive.json'
        def verify():
            with contextlib.redirect_stdout(io.StringIO()):seal.verify(SimpleNamespace(data_root=DATA,
                archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=pointer,maximum_bytes=64*1024**3,maximum_files=1000000))
        verify();gate=DATA/'NativeChecks'/attempt
        process=read(gate/'native-gate/process/result.json')
        assert process['execution']=='timeout' and process['all_processes_closed'] and process['validity']=='provenance_missing'
        assert process['runtime_provenance']=='windows_cooperative_capture_not_ready' or process['cooperative_capture']!='completed'
        context=pipeline.context(SimpleNamespace(source_root=SDK,root_commit=ROOT,data_root=DATA,condition_id=case))
        folder=gate/'native-gate/native/AxoneMainEvaluation'/case
        def raw(name):
            paths=[q for q in (folder/name,folder/(name+'.zlib')) if q.exists()];assert len(paths)==1
            return inventory_module.payload(paths[0])
        def doc(name):return json.loads(raw(name))
        assert doc('condition.json')==context.config and doc('input-condition.json')==context.condition
        assert doc('corpus.json')==context.corpus and doc('training-inputs.json')==context.config['training_binding']
        assert raw('source-archive.json')==context.parent['archive_raw'] and raw('source-training.json')==context.parent['training_raw']
        binding=context.config['training_binding'];analysis=DATA/binding['training_analysis']['data_relative_path']
        assert raw('source-training-analysis.json')==analysis.read_bytes()
        imported=doc('imported-identity.json');lock=doc('pre-test-lock.json');archive=doc('evaluation-archive.json')
        assert imported==json.loads(context.parent['archive_raw'])['physical_identity'] and archive['physical_identity']==lock['identity']
        assert archive['dynamic_checkpoint'] is False and archive['training_attested'] is False
        packets=[]
        for item in original['packets']:
            records=[]
            for record in [item['trace'],*item['companions']]:
                path=Path(record['path']);assert path.parent==folder and inventory_module.record(path)==record
                stored=path.read_bytes();decoded=inventory_module.payload(path)
                records.append(dict(path=path.name,encoding='qt-qcompress-zlib-v1' if path.suffix=='.zlib' else 'identity',
                    stored_bytes=len(stored),stored_sha256=sha(stored),raw_bytes=len(decoded),raw_sha256=sha(decoded)))
            lookup={r['path']:r for r in records};name=item['id']
            def member(suffix):
                choices=[r for n,r in lookup.items() if n in (name+suffix,name+suffix+'.zlib')];assert len(choices)==1;return choices[0]
            packets.append(dict(id=name,trace=member('.csv'),observation=member('-observation.json'),physical=member('-physical.json')))
        def progress(n,total):
            state.update(progress_windows=n,candidate_windows=total)
            if n==1 or n%10==0 or n==total:save()
        audit=partial.audit(folder,packets,context.corpus,doc('calibration.json'),imported,lock,codec,checker,canonical,progress)
        assert audit['actual_windows']==original['candidate_complete_packets']
        verify()
        state.update(analysis_complete=True,case_id=case,attempt_id=attempt,original_runtime_root=ROOT,
            native_pointer_sha256=sha(pointer.read_bytes()),inventory_sha256=sha(inventory_path.read_bytes()),
            original_process=process,derived_window_ledger=packets,**audit)
        state['kind']='axone_retained_partial_main_evaluation_analysis'
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();print(json.dumps({k:state.get(k)for k in ('analysis_complete','case_id','actual_windows','error')}))
    return 0 if state['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())

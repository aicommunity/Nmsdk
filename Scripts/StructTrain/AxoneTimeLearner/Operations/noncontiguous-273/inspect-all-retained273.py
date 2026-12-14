"""Inventory every retained CSV's format; never repair or accept a numeric Test."""
import csv,hashlib,importlib.util,io,json,math,socket,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
OUT=C/'noncontiguous273-csv-forensic-owner-01';REVIEW=DATA/'Reviews/noncontiguous273-csv-forensic-01'
sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
CASE='axone_span200_c1000pf_ns_hetero_s07_b2048'

def read(path):return json.loads(Path(path).read_bytes())
def record(path):
    path=Path(path)
    with path.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=digest)
def save(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')

def worker():
    state=dict(kind='axone_all_retained_CSV_structure_forensic',finished=False,complete=False,models_executed=False,
        invalid_trace_promoted=False,missing_values_reconstructed=False,numeric_acceptance_attested=False,checked_files=0,invalid=[])
    try:
        code=SDK/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py'
        assert record(code)==dict(bytes=27615,sha256='6d949508c96569f1c724e9ac5c9e276c6660e61511c7be69d8402a759d2f6150')
        spec=importlib.util.spec_from_file_location('all273_actual_codec',code);codec=importlib.util.module_from_spec(spec);spec.loader.exec_module(codec)
        folder=DATA/'NativeChecks/peer-main-b80d969b-062-01/native-gate/native/AxoneMainEvaluation'/CASE
        study=read(folder/'study.json');before=record(folder/'study.json')
        assert before==dict(bytes=560883,sha256='1d77760086bce37d54a96d72ab743b8e2b3dc99422aed097701c612b9b323fc5')and len(study['index'])==214
        inventory=[];baseline=None
        for item in study['index']:
            raw=codec.payload(folder,item['trace']);table=csv.reader(io.StringIO(raw.decode('utf-8'),newline=''));header=next(table)
            if baseline is None:baseline=header
            count=bad=nonfinite=0;examples=[]
            for row in table:
                count+=1
                if len(row)!=len(header):
                    bad+=1
                    if len(examples)<3:examples.append(dict(data_row=count-1,columns=len(row)))
                for value in row:
                    try:valid=math.isfinite(float(value))
                    except (TypeError,ValueError):valid=False
                    if not valid:nonfinite+=1
            valid=len(header)==15 and header==baseline and count==30001 and bad==nonfinite==0
            entry=dict(id=item['id'],trace_record=item['trace'],raw_bytes=len(raw),header_columns=len(header),
                data_rows=count,malformed_rows=bad,invalid_numeric_cells=nonfinite,ends_with_newline=raw.endswith(b'\n'),format_complete=valid)
            inventory.append(entry)
            if not valid:
                observation=json.loads(codec.payload(folder,item['observation']))
                state['invalid'].append(dict(entry,malformed_row_examples=examples,native_observation_samples=len(observation['samples'])))
            state['checked_files']=len(inventory)
            if len(inventory)%10==0 or len(inventory)==214:save(REVIEW/'verification.json',state)
        assert record(folder/'study.json')==before
        save(REVIEW/'csv-inventory.json',inventory)
        state.update(complete=True,case_id=CASE,study_record=before,valid_format_files=sum(row['format_complete']for row in inventory),
            complete_CSV_inventory=dict(path=str(REVIEW/'csv-inventory.json'),**record(REVIEW/'csv-inventory.json')),
            all_payload_hashes_verified=True,CSV_format_check_is_not_numeric_identity_audit=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(REVIEW/'verification.json',state);return 0 if state['complete']else 1

def main():
    assert not OUT.exists();OUT.mkdir();state=dict(kind='axone_all_retained_CSV273_forensic_owner',finished=False,complete=False,models_executed=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,
            memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=3600)as owned:job=owned.wait()
        state['owned_job']=job;save(OUT/'result.json',state);proof=read(REVIEW/'verification.json');state['verification']=proof
        assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
        assert proof['finished']and proof['complete']and proof['checked_files']==214;state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state);return 0 if state['complete']else 1

if __name__=='__main__':
    assert sys.argv[1:]in ([],['--worker'])
    raise SystemExit(worker()if sys.argv[1:]else main())

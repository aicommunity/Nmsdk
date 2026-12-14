"""Inspect the first structurally rejected saved trace; execute no model."""
import csv,hashlib,importlib.util,io,json,socket,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');OUT=C/'g06-trace265-forensic-owner-01'
REVIEW=DATA/'Reviews/g06-trace265-forensic-01';sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(path):return json.loads(Path(path).read_bytes())
def record(path):
    raw=Path(path).read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def worker():
    state=dict(kind='axone_saved_trace_structure_forensic',complete=False,finished=False,models_executed=False,
        invalid_trace_promoted=False,missing_values_reconstructed=False)
    try:
        path=SDK/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py'
        assert record(path)==dict(bytes=27615,sha256='6d949508c96569f1c724e9ac5c9e276c6660e61511c7be69d8402a759d2f6150')
        spec=importlib.util.spec_from_file_location('trace265_actual_codec',path);codec=importlib.util.module_from_spec(spec);spec.loader.exec_module(codec)
        gate=DATA/'NativeChecks/peer-main-b80d969b-062-01';folder=gate/'native-gate/native/AxoneMainEvaluation/axone_span200_c1000pf_ns_hetero_s07_b2048'
        study=read(folder/'study.json');artifacts={row['path']:row for row in study['artifacts']}
        before=record(folder/'study.json');names=['test181','test182','test183'];rows=[]
        for name in names:
            def payload(suffix):
                choices=[row for key,row in artifacts.items()if key in(name+suffix,name+suffix+'.zlib')];assert len(choices)==1
                return codec.payload(folder,choices[0]),choices[0]
            raw,ref=payload('.csv');table=list(csv.reader(io.StringIO(raw.decode('utf-8'),newline='')))
            header=table[0];bad=[dict(data_row=i,columns=len(row),tick=(row[0]if row else None))for i,row in enumerate(table[1:])if len(row)!=len(header)]
            observation,_=payload('-observation.json');physical,_=payload('-physical.json');observation=json.loads(observation);physical=json.loads(physical)
            rows.append(dict(id=name,trace_record=ref,raw_bytes=len(raw),header_columns=len(header),data_rows=len(table)-1,
                malformed_rows=bad[:10],malformed_row_count=len(bad),last_row_columns=len(table[-1]),
                last_row_tick=(table[-1][0]if table[-1]else None),ends_with_newline=raw.endswith(b'\n'),
                native_observation_samples=len(observation['samples']),native_sample_fields=sorted(observation['samples'][0]),
                physical_payload_fields=sorted(physical),within_window_tree_identity_equal=physical['tree_model_identity']==physical['tree_model_identity_after'],
                within_window_receiver_identity_equal=physical['receiver_model_identity']==physical['receiver_model_identity_after']))
        assert record(folder/'study.json')==before
        state.update(complete=True,case_id=study['id'],study_record=before,traces=rows,all_payload_hashes_verified=True,
            numeric_acceptance_not_replaced_by_structure_check=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(Path.cwd()/'verification.json',state);return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir();state=dict(kind='axone_trace265_forensic_owner',complete=False,finished=False,models_executed=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=3600)as worker_job:job=worker_job.wait()
        state['owned_job']=job;save(OUT/'result.json',state);proof=read(REVIEW/'verification.json');state['verification']=proof
        assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
        assert proof['complete']and proof['finished'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())

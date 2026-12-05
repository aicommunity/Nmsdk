"""Inventory the original closed P6 failures; no model, calibration or classification."""
import argparse,contextlib,hashlib,importlib.util,io,json,os,re,socket,sys,traceback,zlib
from pathlib import Path
from types import SimpleNamespace
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\0af2f8e0');ROOT='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    raw=Path(p).read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def payload(p):
    raw=Path(p).read_bytes()
    if str(p).endswith('.zlib'):
        assert len(raw)>4,'qt_compression_header_missing'
        size=int.from_bytes(raw[:4],'big');assert 0<=size<=64*1024**2,'qt_raw_size_budget'
        d=zlib.decompressobj();raw=d.decompress(raw[4:],size+1)
        assert len(raw)==size and d.eof and not d.unused_data and not d.unconsumed_tail,'payload_decode_budget_or_truncation'
    return raw
def json_member(folder,name):
    paths=[folder/name,folder/(name+'.zlib')];paths=[p for p in paths if p.exists()]
    assert len(paths)<=1,'ambiguous_raw_and_compressed_payload'
    return (paths[0],json.loads(payload(paths[0])))if paths else(None,None)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    assert socket.gethostname().upper()=='AQUA3060';out=a.output.resolve();assert out.parent==CTL and not out.exists();out.mkdir()
    os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
    sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_matrix as matrix
    spec=importlib.util.spec_from_file_location('main_p6_failed_archive',SDK/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
    seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    state=dict(kind='axone_main_p6_first_group_failure_inventory',complete=False,root_commit=ROOT,
        original_failures_preserved=True,models_executed_by_reader=False,training_repeated=False,native_repeated=False,
        classification_attested=False,first_group_scientific_evaluation_complete=False,
        remaining_groups_admitted_by_this_inventory=False,cases=[])
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    try:
        group=DATA/'Experiments/main-eval-native-0af2f8e0-g00-01/result.json';g=read(group)
        assert g['finished']and not g['native_group_complete']and g['all_owned_worker_jobs_closed']and g['root_commit']==ROOT
        continuation=CTL/'main-p6-remaining-211-01/result.json';c=read(continuation)
        assert c['finished']and not c['complete']and c['batches']==[] and c['completed_groups']==0
        assert 'original_first_group_owner_failed_no_automatic_retry'in c['error']
        state.update(group_result=record(group),closed_continuation=record(continuation),
            legacy_continuation_started_no_remaining_batch=True)
        ids=matrix.declaration()['groups'][0]['condition_ids']
        index=read(SDK/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-axone-evaluation-index.json')
        for selected in ids:
            ordinal=list(index['configurations']).index(selected);attempt=f'ae-{ROOT[:8]}-{ordinal:03d}-01'
            gate=DATA/'NativeChecks'/attempt;pointer=DATA/'Seals'/attempt/'pointer.archive.json'
            with contextlib.redirect_stdout(io.StringIO()):
                seal.verify(SimpleNamespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
                    verify_pointer=pointer,maximum_bytes=64*1024**3,maximum_files=1000000))
            native=read(gate/'result.json');process_path=gate/'native-gate/process/result.json';process=read(process_path)
            assert native['source_commit']==ROOT and native['selected_test_id']==\
                'P6Main/AxoneMainEvaluation.ImportsCalibratesAndEvaluatesDeclaredOutcome/'+selected
            assert native['native_checks_passed']is False and process['all_processes_closed']is True
            folder=gate/'native-gate/native/AxoneMainEvaluation'/selected
            csvs=sorted([p for p in folder.iterdir()if p.is_file()and(p.name.endswith('.csv')or p.name.endswith('.csv.zlib'))])
            packets=[];incomplete=[]
            for trace in csvs:
                name=re.sub(r'\.csv(?:\.zlib)?$','',trace.name)
                if not(re.fullmatch(r'(?:cal|test|historical)\d+',name)or name=='target-replay'):continue
                raw=payload(trace);lines=raw.count(b'\n')+int(bool(raw)and not raw.endswith(b'\n'));samples=lines-1
                companions=[];missing=[]
                for suffix in('-observation.json','-physical.json'):
                    path,value=json_member(folder,name+suffix)
                    if path is None:missing.append(suffix)
                    else:companions.append(record(path))
                item=dict(id=name,trace=record(trace),samples_by_line_count=samples,companions=companions)
                if samples==30001 and not missing:packets.append(item)
                else:incomplete.append(dict(item,missing_companions=missing))
            meta={}
            for name in('calibration.json','evaluation-archive.json','pre-test-lock.json','study.json'):
                path,value=json_member(folder,name)
                if path is not None:
                    meta[name]=dict(record=record(path),kind=value.get('kind'),complete=value.get('complete'),
                        calibration_complete=value.get('calibration_complete'),threshold=value.get('threshold'),
                        classifier_accepted_before_test=value.get('classifier_accepted_before_test'),
                        dynamic_checkpoint=value.get('dynamic_checkpoint'),training_attested=value.get('training_attested'))
            phases={phase:sum(re.fullmatch(phase+r'\d+',r['id'])is not None for r in packets)for phase in('cal','test','historical')}
            phases['cold_target_replay']=sum(r['id']=='target-replay'for r in packets)
            row=dict(case_id=selected,attempt_id=attempt,native_pointer=record(pointer),process_result=record(process_path),
                execution=process['execution'],validity=process['validity'],reason=process.get('reason'),
                wall_seconds=process.get('wall_seconds'),all_processes_closed=process['all_processes_closed'],
                runtime_provenance=process.get('runtime_provenance'),cooperative_capture=process.get('cooperative_capture'),
                native_checks_passed=False,candidate_complete_packets=len(packets),phase_counts=phases,
                metadata=meta,incomplete_packets=incomplete,packets=packets,
                completeness_scope='Trace line counts and parseable companion JSON only; numeric/identity audit still required')
            state['cases'].append(row);save()
        state.update(complete=True,conditions=10,all_native_jobs_closed=True,
            candidate_complete_packets=sum(r['candidate_complete_packets']for r in state['cases']),
            timeout_conditions=sum(r['execution']=='timeout'for r in state['cases']),
            frozen_post_calibration_models_present=sum('evaluation-archive.json'in r['metadata']for r in state['cases']))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save()
    compact=dict(state,cases=[{k:v for k,v in row.items()if k not in('packets','incomplete_packets')}|
        dict(incomplete_packets=len(row['incomplete_packets']),last_candidate_packet_ids=[r['id']for r in row['packets'][-3:]])for row in state['cases']])
    (out/'compact-result.json').write_text(json.dumps(compact,indent=2)+'\n')
    return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())

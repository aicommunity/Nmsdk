"""Generate missing-window declarations from retained real evidence; no models."""
import hashlib,json,zlib
from pathlib import Path
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
PREFIX=BASE+'P6/retained-main-continuation-v1/'
ROOT='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'

def need(v,reason):
    if not v:raise ValueError('retained_main_generation_'+reason)
def read(p):return json.loads(Path(p).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def record(p):
    raw=Path(p).read_bytes();return dict(bytes=len(raw),sha256=sha(raw))
def dump(v):return (json.dumps(v,indent=2,allow_nan=False)+'\n').encode()
def payload_record(data,p):
    raw=p.read_bytes();need(p.is_relative_to(data),'archive_member_scope')
    if p.suffix=='.zlib':
        need(len(raw)>4,'qt_header');size=int.from_bytes(raw[:4],'big');need(0<size<=512*1024**2,'raw_budget')
        d=zlib.decompressobj();decoded=d.decompress(raw[4:],size+1)
        need(len(decoded)==size and d.eof and not d.unused_data and not d.unconsumed_tail,'qt_payload')
        encoding='qt-qcompress-zlib-v1'
    else:decoded=raw;encoding='identity'
    return dict(data_relative_path=p.relative_to(data).as_posix(),stored_bytes=len(raw),stored_sha256=sha(raw),
        raw_bytes=len(decoded),raw_sha256=sha(decoded),encoding=encoding),decoded
def pointer_record(data,p):
    v=read(p);return dict(archive_relative=p.relative_to(data).as_posix(),manifest_sha256=v['manifest']['sha256'],**record(p))

def generate(source,data,models,partial_reports):
    source=Path(source);data=Path(data)
    need(models['kind']=='axone_retained_p6_post_cal_models_audit' and models['complete'] and len(models['cases'])==10,'ten_audited_models')
    index=read(source/(BASE+'P6/main-axone-evaluation-index.json'));ids=sorted(index['configurations'])[:10]
    need([r['case_id']for r in partial_reports]==[r['case_id']for r in models['cases']]==ids,'original_first_group')
    files={};generated=[]
    for r,model in zip(partial_reports,models['cases']):
        case=r['case_id'];need(r['analysis_complete'] and r['numeric_identity_audit_complete'] and
            r['original_runtime_root']==ROOT and not r['native_execution_verified'] and not r['complete_test_attested'],'retained_only_scope')
        config_record=index['configurations'][case];raw=(source/config_record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==config_record['canonical_lf_bytes'] and sha(raw)==config_record['canonical_lf_sha256'],'original_configuration')
        original=json.loads(raw);corpus_record=original['corpus_record'];corpus_raw=(source/corpus_record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
        need(len(corpus_raw)==corpus_record['canonical_lf_bytes'] and sha(corpus_raw)==corpus_record['canonical_lf_sha256'],'original_corpus')
        corpus=json.loads(corpus_raw);cal=[w for w in r['checked_windows']if w['phase'] in ('Characterization','Candidate','Confirmation')]
        tests=[w for w in r['checked_windows']if w['phase']=='independent_Test'];n=len(tests)
        need(len(cal)==17 and r['calibration']['state']=='NoMeasuredGap' and r['calibration']['threshold']==1. and
            [w['id']for w in cal]==[f'cal{i}'for i in range(17)]and [w['id']for w in tests]==[f'test{i}'for i in range(n)]and
            0<n<257 and r['actual_windows']==17+n,'complete_original_prefix')
        rows=[corpus['target'],*corpus['independent_test_foils']];windows=[]
        for i in range(n,257):windows.append(dict(id=f'test{i}',phase='independent_Test',corpus_id=rows[i]['id'],role=rows[i]['role']))
        for i,row in enumerate(corpus['historical_matrix']):windows.append(dict(id=f'historical{i}',phase='historical_matrix',corpus_id=row['id'],role=row['role']))
        windows.append(dict(id='target-replay',phase='cold_target_replay',corpus_id=corpus['target']['id'],role=corpus['target']['role']))
        need([{k:w[k]for k in ('id','phase','corpus_id')}for w in windows]==r['missing_windows'] and len(windows)+r['actual_windows']==283,'exact_missing_tail')
        native_pointer=data/'Seals'/r['attempt_id']/'pointer.archive.json'
        need(record(native_pointer)['sha256']==r['native_pointer_sha256'],'original_native_pointer')
        folder=data/'NativeChecks'/r['attempt_id']/'native-gate/native/AxoneMainEvaluation'/case
        archive,archive_raw=payload_record(data,folder/'evaluation-archive.json.zlib');lock,lock_raw=payload_record(data,folder/'pre-test-lock.json.zlib')
        need(archive['raw_sha256']==model['archive_raw_sha256'] and json.loads(archive_raw)['physical_identity']==json.loads(lock_raw)['identity'],'post_cal_model_binding')
        target=next(w for w in r['derived_window_ledger']if w['id']=='test0')['trace'];target_path=folder/target['path']
        replay,replay_raw=payload_record(data,target_path);need(replay['raw_sha256']==target['raw_sha256'],'original_target_samples')
        analysis=data/'Experiments'/f'retained-main-p6-225-{ids.index(case):03d}-01'/'result.json';analysis_pointer=data/'Seals'/analysis.parent.name/'pointer.archive.json'
        need(read(analysis)==r and read(analysis_pointer)['status']['analysis_complete'] is True,'actual_partial_analysis')
        value=dict(kind='axone_retained_main_p6_continuation_condition',schema_version=1,id=case,runtime_execution_allowed=True,
            original_runtime_root=ROOT,original_configuration_record=config_record,corpus_record=corpus_record,
            original_native_pointer=pointer_record(data,native_pointer),partial_analysis_pointer=pointer_record(data,analysis_pointer),
            partial_analysis_result=dict(data_relative_path=analysis.relative_to(data).as_posix(),**record(analysis)),
            post_cal_archive=archive,pre_test_lock=lock,original_test0_trace=replay,post_cal_graph_check=model['archive_checks'],
            completed_test_windows=n,completed_calibration_windows=17,completed_prefix_windows=r['actual_windows'],
            maximum_new_presentations=len(windows),windows=windows,frequency_hz=20000,end_tick=30000,threshold=1.,
            calibration_state='NoMeasuredGap',training_repeated=False,calibration_repeated=False,complete_old_windows_repeated=False,
            original_native_execution_verified=False,original_runtime_uncertainty_preserved=True,dynamic_checkpoint=False,
            classifier_accepted=False,reset_policy='cold_import_then_per_trial_reset',
            interrupted_old_window_preserved=True,new_presentation_of_missing_window_is_explicit_cold_continuation=True)
        path=PREFIX+case+'.json';files[path]=dump(value);generated.append(dict(workspace_path=path,canonical_lf_bytes=len(files[path]),canonical_lf_sha256=sha(files[path])))
    need(sum(len(json.loads(v)['windows'])for v in files.values())==547,'all_missing_windows')
    files[PREFIX+'index.json']=dump(dict(kind='axone_retained_main_p6_continuation_index',schema_version=1,condition_count=10,
        total_new_presentations=547,configurations=generated,model_executed_by_generation=False,
        engineering_and_runtime_admission_still_required=True,source_training_repeated=False))
    return files

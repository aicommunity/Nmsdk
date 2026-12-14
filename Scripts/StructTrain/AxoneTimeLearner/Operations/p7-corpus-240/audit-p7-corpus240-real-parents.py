"""Read60 actual corpus members; do not repeat frames, classification or models."""
import importlib.util,json,socket,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SOURCE=CTL/'p7-corpus240-qualification-01/source';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
sys.path[:0]=[str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'),str(SOURCE),str(SDK)]
import distributed_main_completion as c
import robustness_parent_corpus as p
import bind_robustness_batches as b
out=DATA/'Reviews/p7-corpus240-real-parents-01';assert not out.exists();out.mkdir()
state=dict(kind='axone_P7_actual_parent_corpus_fidelity',finished=False,complete=False,models_executed=False,
    full_parent_inventories_repeated=False,numeric_frame_audits_repeated=False,P7_native_binding_admitted=False,cases=[])
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
save()
try:
    adapter=load('corpus240_archive_input',CTL/'qualified-science234-source-01/Seal-Server15Attempt.py')
    codec=load('corpus240_metadata_codec',SOURCE/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py')
    matrix_path=DATA/'Seals/local-p6-group-matrix-41f4f1c4-execution-02/pointer.archive.json'
    matrix_proof=c.pointer(DATA,c.pointer_ref(DATA,matrix_path),adapter,'analysis')
    matrix=c.read(c.member(DATA,matrix_proof['attempt_relative'])/'result.json');assert matrix['evaluation_matrix_complete']is True and len(matrix['cases'])==50
    joins_path=CTL/'retained-main235-catalog-join-01/result.json';joins=c.read(joins_path);assert joins['complete']is True and len(joins['cases'])==10
    def audit(name,native,source_native,folder_name,original_unknown):
        span=b.expected_parents()[name][1];declaration=c.read(SOURCE/(c.BASE+f'P7/all-spans-robustness-source-v1/span{span}_f20000.json'))
        folder=c.member(DATA,native['attempt_relative'])/folder_name/name;study=c.read(folder/'study.json');matches=[r for r in study['artifacts']if r['path']in('corpus.json','corpus.json.zlib')];assert len(matches)==1
        entry=matches[0];ref=dict(entry,data_relative_path=(folder/entry['path']).relative_to(DATA).as_posix());ref.pop('path');c.artifact_member(DATA,native,ref)
        path=c.member(DATA,ref['data_relative_path']);raw=codec.payload(path.parent,dict(ref,path=path.name));decoded=json.loads(raw)
        parent=c.member(DATA,source_native['attempt_relative']);runtime=c.read(parent/'runtime.json');protocol=c.read(parent/'source-protocol.json')
        declared={r['workspace_path']:r for r in protocol['source_records']};source=Path(runtime['windows_source_root'])
        source_path=p.registered(source,declared,declaration,decoded);canonical=source_path.read_bytes().replace(b'\r\n',b'\n')
        p.validate((SOURCE/p.source_member(declaration)).read_bytes(),declaration,decoded)
        state['cases'].append(dict(case_id=name,source_family=b.expected_parents()[name][0],span_ms=span,source_record=declaration['parent_corpus_record'],
            native_corpus_record=ref,native_copy_is_canonical_LF_bytes=raw==canonical,full_decoded_corpus_equal=True,
            original_main_runtime_unknown_preserved=original_unknown));save()
    for row in matrix['cases']:
        path=Path(row['native_pointer']['path']);assert c.record(path)=={k:row['native_pointer'][k]for k in('bytes','sha256')}
        native=c.pointer(DATA,c.pointer_ref(DATA,path),adapter,'accepted_native',full=False)
        audit(row['case_id'],native,native,'native-gate/native/AxoneAllSpansLocalM4Evaluation',False)
    for row in joins['cases']:
        refs=row['references'];native=c.pointer(DATA,refs['tail_native_pointer'],adapter,'accepted_native',full=False)
        old=c.pointer(DATA,refs['original_native_pointer'],adapter,'original_failed_native',full=False)
        audit(row['case_id'],native,old,'native-gate/native/AxoneRetainedMainEvaluation',True)
    expected={name for name,(family,span)in b.expected_parents().items()if family=='P5'}|set(c.universe()[:10])
    assert len(state['cases'])==60 and {r['case_id']for r in state['cases']}==expected
    state.update(complete=True,canonical_native_copies=sum(r['native_copy_is_canonical_LF_bytes']for r in state['cases']),
        reformatted_native_copies=sum(not r['native_copy_is_canonical_LF_bytes']for r in state['cases']),all_five_spans_verified=True)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)

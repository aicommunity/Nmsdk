"""Read all ten actual composites; no new model or repeated numeric audit."""
import importlib.util,json,socket,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
OWN=CTL/'retained-p7-parent239-source-01';out=DATA/'Reviews/retained-p7-parent239-actual-01'
assert not out.exists();out.mkdir();sys.path[:0]=[str(OWN),str(SDK/'Scripts/StructTrain/AxoneTimeLearner'),str(SDK)]
import distributed_main_completion as c
import retained_p7_parent as p
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
state=dict(kind='axone_retained_p7_parent_actual_readback',finished=False,complete=False,models_executed=False,
    numeric_audits_repeated=False,P7_native_binding_admitted=False,full_archive_inventories_verified=False,cases=[])
def save():(out/'result.json').write_text(json.dumps(state,indent=2,allow_nan=False)+'\n')
save()
try:
    adapter=load('retained_p7_parent239_archive_input',CTL/'qualified-science234-source-01/Seal-Server15Attempt.py')
    codec=load('retained_p7_parent239_metadata_codec',SDK/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py')
    join_path=CTL/'retained-main235-catalog-join-01/result.json';join_record=c.record(join_path);join=c.read(join_path)
    assert join['finished']is True and join['complete']is True and [r['case_id']for r in join['cases']]==c.universe()[:10]
    for row in join['cases']:
        value=p.read_parent(DATA,row['references'],adapter,codec,full=True)
        assert value['summary']['case_id']==row['case_id']and value['full_archive_inventories_verified']is True
        state['cases'].append(dict(**value['summary'],full_archive_inventories_verified=True,old_final_study_invented=False,
            original_native_execution_verified=False,composite_native_execution_verified=False,new_tail_native_execution_verified=True))
        save()
    assert c.record(join_path)==join_record
    totals={key:sum(r['quantities'][key]for r in state['cases'])for key in('original_windows','new_windows','complete_windows','complete_samples')}
    assert totals==dict(original_windows=2283,new_windows=547,complete_windows=2830,complete_samples=84902830)
    state.update(complete=True,full_archive_inventories_verified=True,totals=totals,prior_join=dict(path=str(join_path),**join_record))
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)

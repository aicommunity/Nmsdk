"""Join actual ten completed tails to retained prefixes; no model or numeric replay."""
import importlib.util,json,socket,subprocess,sys,traceback
from pathlib import Path
sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=CTL/'distributed-p7-guard238-source-01';out=CTL/'retained-main235-catalog-join-01'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.path.insert(0,str(OWN))
import distributed_main_completion as c
state=dict(kind='axone_retained_main_completion_catalog_join',finished=False,complete=False,models_executed=False,
    full_archive_and_numeric_audits_repeated=False,full_main_P6_catalog_accepted=False,
    original_native_execution_verified=False,composite_native_execution_verified=False,original_runtime_uncertainty_preserved=True)
def save():(out/'result.json').write_text(json.dumps(state,indent=2,allow_nan=False)+'\n')
save()
try:
    publication=c.read(CTL/'retained-main235-catalog-join-publication-01.json');pack=CTL/publication['pack']['name']
    assert c.record(pack)=={k:publication['pack'][k]for k in('bytes','sha256')}
    git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    command=[git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner']
    with pack.open('rb')as f:done=subprocess.run(command+['index-pack','--stdin'],stdin=f,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
    assert done.returncode==0,done.stderr.decode(errors='replace')
    published=subprocess.check_output(command+['show',publication['producer_root']+':Scripts/StructTrain/AxoneTimeLearner/Operations/distributed-p7-guard-238/'+Path(__file__).name],creationflags=0x08000000)
    assert published==Path(__file__).read_bytes().replace(b'\r\n',b'\n')
    manifest=c.read(OWN/'source.json');source_record=next(r for r in manifest['files']if r['name']=='distributed_main_completion.py')
    assert manifest['producer_source_commit']=='bb4861e4e007a1b00aa13e10f4d4a5c122181285'and c.record(Path(c.__file__))=={k:source_record[k]for k in('bytes','sha256')}
    owner_path=CTL/'qualified-science235-retained-first-owner-01/result.json';owner_record=c.record(owner_path);owner=c.read(owner_path)
    assert owner.get('kind')=='axone_retained_main_group_owner'and owner['finished']is True and owner['complete']is True and owner['all_owned_worker_jobs_closed']is True
    assert owner['training_repeated']is False and owner['calibration_repeated']is False and owner['original_native_execution_verified']is False and owner['original_runtime_uncertainty_preserved']is True
    SDK=c.SDKS/c.TAIL[:8];index=c.read(SDK/(c.BASE+'P6/retained-main-continuation-v1/index.json'))
    conditions=[c.source_document(SDK,r)for r in index['configurations']];assert [r['case_id']for r in owner['cases']]==[r['id']for r in conditions]and len(conditions)==10
    adapter_path=CTL/'qualified-science234-source-01/Seal-Server15Attempt.py';spec=importlib.util.spec_from_file_location('retained235_join_input_adapter',adapter_path)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter);adapter.root_identity(DATA,c.ARCHIVE)
    rows=[]
    for row,condition in zip(owner['cases'],conditions):
        assert row['native_checks_passed']is True and row['reader_complete']is True and c.natural(row['reader_owned_job'])
        proofs={};refs={}
        for key,path,role in [('original_native_pointer',c.member(DATA,condition['original_native_pointer']['archive_relative']),'original_failed_native'),
            ('partial_analysis_pointer',c.member(DATA,condition['partial_analysis_pointer']['archive_relative']),'analysis'),
            ('tail_native_pointer',Path(row['native_pointer']),'accepted_native'),('tail_analysis_pointer',Path(row['analysis_pointer']),'analysis')]:
            refs[key]=c.pointer_ref(DATA,path);proofs[key]=c.pointer(DATA,refs[key],adapter,role,full=False)
        partial_path=c.member(DATA,proofs['partial_analysis_pointer']['attempt_relative'])/'result.json';tail_path=c.member(DATA,proofs['tail_analysis_pointer']['attempt_relative'])/'result.json'
        partial=c.read(partial_path);tail=c.read(tail_path)
        assert c.record(partial_path)=={k:condition['partial_analysis_result'][k]for k in('bytes','sha256')}
        assert partial['native_pointer_sha256']==refs['original_native_pointer']['sha256']and tail['source_commit']==c.TAIL
        assert tail['native_pointer']['sha256']==refs['tail_native_pointer']['sha256']and tail['original_native_pointer']['sha256']==refs['original_native_pointer']['sha256']and tail['partial_pointer']['sha256']==refs['partial_analysis_pointer']['sha256']
        original=c.source_document(SDK,condition['original_configuration_record']);value=c.retained_row(condition,original,partial,tail,refs)
        assert value['composite_native_execution_verified']is False and value['classifier_accepted_before_test']is False and value['diagnostic_evaluation']is True
        for key in ('post_cal_archive','pre_test_lock'):c.artifact_member(DATA,proofs['original_native_pointer'],condition[key])
        rows.append(dict(case_id=row['case_id'],quantities=value['quantities'],new_native_execution_verified=True,original_native_execution_verified=False,
            composite_native_execution_verified=False,classifier_accepted=False,diagnostic_evaluation=True,calibration=value['calibration'],
            independent_counts=value['independent_counts'],historical_counts=value['historical_counts'],references=refs,
            partial_analysis_result=dict(path=str(partial_path),**c.record(partial_path)),tail_analysis_result=dict(path=str(tail_path),**c.record(tail_path))))
    assert c.record(owner_path)==owner_record
    totals={key:sum(r['quantities'][key]for r in rows)for key in('original_windows','new_windows','complete_windows','original_samples','new_samples','complete_samples')}
    assert totals['original_windows']==2283 and totals['new_windows']==547 and totals['complete_windows']==2830
    state.update(complete=True,cases=rows,totals=totals,producer_root=publication['producer_root'],source_reader_producer=manifest['producer_source_commit'],owner=dict(path=str(owner_path),**owner_record))
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)

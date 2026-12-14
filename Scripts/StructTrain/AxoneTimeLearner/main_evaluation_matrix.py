"""Finite 260-case P6 ordering and a real first-group review; never execute models."""
from __future__ import annotations
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import re
import subprocess
from types import SimpleNamespace

from . import main_canonical_phase as matrix
from . import main_evaluation_lineage as h
from .windows_group_reservation import record

PLAN='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-matrix-26x10-v1/plan.json'
REVIEW='axone_main_evaluation_first_group_review'


def declaration():
    ids=sorted(matrix.all_ids())
    return dict(kind='axone_main_evaluation_matrix_plan',schema_version=1,plan_id='P6-main-matrix-26x10-v1',
        scientific_protocol_id='P6-main-axone-evaluation-v3',runtime_execution_allowed=False,
        scope='Order only; bound conditions, native admission and first-group review remain mandatory',
        condition_count=260,group_count=26,maximum_native_workers=10,maximum_reader_workers=1,
        first_group_review_required=True,order_independent_of_training_outcomes=True,
        training_repeated=False,native_retries_allowed=False,
        groups=[dict(ordinal=i//10,condition_ids=ids[i:i+10])for i in range(0,len(ids),10)])


def validate(value):
    h.need(type(value) is dict and all(type(value.get(k)) is int for k in
        ('schema_version','condition_count','group_count','maximum_native_workers','maximum_reader_workers')) and
        all(type(value.get(k)) is bool for k in ('runtime_execution_allowed','first_group_review_required',
            'order_independent_of_training_outcomes','training_repeated','native_retries_allowed')) and
        type(value.get('groups')) is list and all(type(g) is dict and type(g.get('ordinal')) is int and type(g.get('condition_ids')) is list
            for g in value['groups']),'main_eval_matrix_plan_types')
    h.need(value==declaration(),'main_eval_matrix_exact_finite_plan_required')
    return value['groups']


def locations(data,root,ordinal):
    h.need(type(ordinal) is int and 0<=ordinal<26,'main_eval_matrix_group_ordinal')
    name=f'main-eval-native-{root[:8]}-g{ordinal:02}-01'
    return data/'Experiments'/name,data/'Seals'/name/'pointer.archive.json'


def completed(c,root):
    """An existing sealed first reader is reused, never submitted again."""
    pipeline=c.data/'Experiments'/('pipeline-'+c.attempt)
    if not pipeline.exists():return None
    from . import run_main_evaluation_pipeline as p
    pp=c.data/'Seals'/pipeline.name/'pointer.archive.json'
    h.verified_pointer(c.data,pp,c.seal,False);state=h.read(pipeline/'result.json')
    h.need(state.get('finished') is True and state.get('analysis_complete') is True and
        state.get('independent_evaluation_audit_complete') is True and state.get('classification_evaluated') is True and
        state.get('training_executed_by_pipeline') is False and state.get('condition_id')==c.config['id'] and
        state.get('attempt_id')==c.attempt and state.get('root_commit')==root,
        'main_eval_matrix_existing_reader_not_complete_no_automatic_retry')
    native_path=c.data/'Seals'/c.attempt/'pointer.archive.json'
    h.need(record(native_path)==state['native_pointer'],'main_eval_matrix_reader_native_pointer_changed')
    native=p.verified_native(c,native_path,root,c.config['id'])
    analysis_path=Path(state['analysis_pointer']['path']).resolve(strict=True)
    h.need(record(analysis_path)==state['analysis_pointer'],'main_eval_matrix_reader_analysis_pointer_changed')
    h.need(analysis_path==c.data/'Seals'/(c.attempt+'-analysis-01')/'pointer.archive.json',
        'main_eval_matrix_first_reader_pointer_scope')
    h.verified_pointer(c.data,analysis_path,c.seal,False)
    analysis=h.read(c.data/h.read(analysis_path)['attempt_relative']/'result.json')
    p.checked_analysis(analysis,c,native,c.config['id']);p.checked_reader_job(state['reader_job'])
    return dict(case_id=c.config['id'],native_pointer=record(native_path),analysis_pointer=record(analysis_path),
        pipeline_pointer=record(pp),classifier_accepted_before_test=analysis['classifier_accepted_before_test'],
        diagnostic_evaluation=analysis['diagnostic_evaluation'],source_training_complete=analysis['source_training_complete'],
        source_training_native_execution_verified=analysis.get('source_training_native_execution_verified',True),
        actual_windows=analysis['actual_windows'],actual_samples=analysis['actual_samples'])


def review_first(source,data,root,group_pointer,seal,contexts,output,plan_record,producer_root):
    from . import main_evaluation_group_state as native_group
    ids=declaration()['groups'][0]['condition_ids']
    h.need(list(contexts)==ids and not output.exists() and output.is_relative_to(data/'Experiments'),
        'main_eval_matrix_first_review_finite_scope')
    h.need(Path(group_pointer).resolve(strict=True)==locations(data,root,0)[1],
        'main_eval_matrix_first_review_group_zero_required')
    admission=native_group.verify(data,group_pointer,seal,root,source)
    rows=[completed(contexts[selected],root)for selected in ids]
    h.need(all(rows),'main_eval_matrix_first_review_needs_ten_real_readers')
    sizes=[]
    for selected,row in zip(ids,rows):
        native=h.read(row['native_pointer']['path']);limits=contexts[selected].config['execution_limits']
        h.need(native['total_bytes']<=limits['maximum_primary_bytes']+limits['maximum_log_bytes']+16*1024**2,
            'main_eval_matrix_first_native_package_exceeds_forecast')
        sizes.append(native['total_bytes'])
    raw=Path(__file__).read_bytes().replace(b'\r\n',b'\n')
    value=dict(kind=REVIEW,schema_version=1,analysis_complete=True,root_commit=root,plan_record=plan_record,
        producer_root=producer_root,producer_canonical_lf_bytes=len(raw),producer_canonical_lf_sha256=h.sha(raw),
        native_group_pointer=record(group_pointer),native_group_admission=admission,cases=rows,
        conditions=10,actual_windows=sum(r['actual_windows']for r in rows),
        actual_samples=sum(r['actual_samples']for r in rows),maximum_native_package_bytes=max(sizes),
        total_native_package_bytes=sum(sizes),models_executed_by_review=False,training_repeated=False,
        classification_success_required=False,remaining_groups_admitted=True,
        scope='Closed Native and independent reader evidence; storage measured; native limits verified by the existing gate')
    output.mkdir();(output/'result.json').write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
    with redirect_stdout(io.StringIO()):
        seal.seal(SimpleNamespace(data_root=data,archive_id=h.ARCHIVE,attempt=output,role='analysis',seal_id=output.name,
            maximum_bytes=16*1024**2,maximum_files=100))
    return data/'Seals'/output.name/'pointer.archive.json'


def verify_review(data,pointer,seal,root,plan_record):
    """Reuse a sealed review and its unchanged pointers; do not rescore CSVs."""
    sealed=h.verified_pointer(data,pointer,seal,False);value=h.read(h.member(data,sealed['attempt_relative'])/'result.json')
    ids=declaration()['groups'][0]['condition_ids']
    h.need(value.get('kind')==REVIEW and type(value.get('schema_version')) is int and value.get('schema_version')==1 and value.get('analysis_complete') is True and
        value.get('root_commit')==root and value.get('plan_record')==plan_record and value.get('conditions')==10 and
        value.get('models_executed_by_review') is False and value.get('training_repeated') is False and
        value.get('classification_success_required') is False and value.get('remaining_groups_admitted') is True and
        [r['case_id']for r in value['cases']]==ids,'main_eval_matrix_real_first_review_required')
    h.need(re.fullmatch('[0-9a-f]{40}',value.get('producer_root','')),'main_eval_matrix_review_exact_producer')
    git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    raw=subprocess.check_output([git,'-C',r'C:\Projects\nmsdk-axone-timelearner','show',
        value['producer_root']+':'+h.SCRIPTS+'main_evaluation_matrix.py'],creationflags=0x08000000)
    h.need(len(raw)==value['producer_canonical_lf_bytes'] and h.sha(raw)==value['producer_canonical_lf_sha256'],
        'main_eval_matrix_review_producer_not_published')
    refs=[value['native_group_pointer']]+[r[k]for r in value['cases']for k in ('native_pointer','analysis_pointer','pipeline_pointer')]
    for ref in refs:
        path=Path(ref['path']).resolve(strict=True)
        h.need(path.is_relative_to(data/'Seals') and record(path)==ref,'main_eval_matrix_first_review_pointer_changed')
    return dict(pointer=record(pointer),manifest_sha256=sealed['manifest']['sha256'])

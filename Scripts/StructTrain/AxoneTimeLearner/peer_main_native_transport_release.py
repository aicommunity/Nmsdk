"""A compute slot, never a classifier or full numeric-reading certificate."""
import argparse,contextlib,importlib.util,io,json,re
from pathlib import Path
import peer_main_evaluation as p
import peer_main_publication as pub
import peer_main_transport_audit as transported
import qualified_axone_runtime as q
import peer_main_pipeline_queue as queue
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');CTL=Path(r'C:\Projects\nmsdk-axone-control');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')

def build(directory,output,producer):
    directory=Path(directory).resolve(strict=True);output=Path(output)
    p.need(output.parent.resolve(strict=True).is_relative_to(CTL)and not output.exists()and re.fullmatch('[0-9a-f]{40}',producer),'release_fresh_own_output')
    spec=importlib.util.spec_from_file_location('pipeline250_archive',Path(__file__).parent/'Seal-Server15Attempt.py');seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    seal.root_identity(DATA,pub.ARCHIVE)
    index_path=directory/'index.json';index=q.read(index_path);p.publication_valid(q.read(directory/'publication.json'),index,q.record(index_path))
    group=index['group_ordinal'];node=index['execution_node'];name=f'peer-main-b80d969b-g{group:02d}-{pub.NODES[node]}-01'
    group_path=DATA/'Experiments'/name/'result.json';closed=q.read(group_path);before=q.record(group_path)
    p.need(closed['finished']is True and closed['complete']is True and closed['all_owned_worker_jobs_closed']is True and
        closed['group_ordinal']==group and closed['execution_node']==node and closed['compiled_root_commit']==p.ROOT and closed['archive_drive']['released']is True,
        'release_same_closed_consolidated_group')
    cases=[]
    for ref in index['contracts']:
        path=directory/ref['filename'];p.need(q.record(path)=={k:ref[k]for k in('bytes','sha256')},'release_exact_contract')
        contract=q.read(path);native=DATA/'NativeChecks'/contract['attempt_id'];pointer=DATA/'Seals'/contract['attempt_id']/'pointer.archive.json'
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id=pub.ARCHIVE,verify_pointer=pointer,maximum_bytes=32*1024**3,maximum_files=30000))
        proof=q.read(pointer);p.need(proof['status']['role']=='native'and proof['status']['native_checks_passed']is True,'release_actual_accepted_native')
        audit=transported.audit(native,contract,SDK,closed);audit_path=output.parent/('release-'+contract['case_id']+'-transport.json')
        with audit_path.open('x')as file:file.write(json.dumps(audit,indent=2)+'\n')
        cases.append(dict(case_id=contract['case_id'],native_checks_passed=True,native_pointer=pub.reference(DATA,pointer),
            native_manifest_sha256=proof['manifest']['sha256'],transport_audit_complete=True,transport_audit=dict(path=str(audit_path),**q.record(audit_path))))
    p.need(q.record(group_path)==before,'release_closed_group_changed')
    value=dict(kind='axone_peer_main_native_transport_release',schema_version=1,complete=True,models_executed=False,
        compiled_root_commit=p.ROOT,scientific_producer_root=queue.SCIENCE_PRODUCER,metadata_producer_root=producer,group_ordinal=group,execution_node=node,
        all_owned_native_jobs_closed=True,full_numeric_reading_attested=False,classification_attested=False,training_repeated=False,original_g00_repeated=False,
        closed_group_record=dict(path=str(group_path),**before),published_index_record=dict(path=str(index_path),**q.record(index_path)),cases=cases)
    plan=queue.declaration(q.read(SDK/(p.BASE+'P6/main-matrix-26x10-v1/plan.json')));queue.transport_released(plan,group,node,value)
    with output.open('x')as file:file.write(json.dumps(value,indent=2)+'\n')
    return value

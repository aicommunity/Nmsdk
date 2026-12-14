"""Qualify portable Test profiles and real retained sources; zero model calls."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest


def run(controls):
    controls=controls.resolve(strict=True);q=json.loads((controls/'request.json').read_bytes())
    assert sys.platform=='linux' and q['kind']=='dendr_timelearner2_Test_execution_contract_gate'
    assert q['schema_version']==1 and q['worker_host']=='Worker4' and len(set(q['Cal_job_ids']))==8
    base=Path('/home/user/dendr-timelearner2');host=Path('/home/user/Nmsdk-experiments')
    assert controls.parent==base/'controls' and controls.name==q['job_id']
    assert q['unit']=='dendr-timelearner2-'+q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
    for name,sha in q['files'].items():assert hashlib.sha256((controls/name).read_bytes()).hexdigest()==sha
    sdk=base/'sdk/historical-python-support-20261207-a1';sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.external_archive import store
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    context=ArchiveContext(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data'),'dendr-timelearner2',
        q['archive_id'],q['storage_id'],'primary');primary=context.checked()
    before=source_closure(sdk);output=base/'readbacks'/q['job_id'];require(not output.exists(),'Test_gate_new_attempt_required')
    output.mkdir();main=Reservations.open_existing(host/'resource-reservations.sqlite3')
    volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3');lease=disk=None
    def write(name,value):write_json_record(output/name,value,output_root=output)
    try:
        lease=main.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access=a) for p,a in
            ((controls,'read'),(sdk,'read'),(output,'write'))],ttl_seconds=600,
            demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=64*1024**2))
        published=primary/'runs'/q['job_id']
        disk=volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access='write') for p in
            (primary/'objects',published)],ttl_seconds=600,demands=dict(disk_bytes=64*1024**2))
        write('reservations.json',dict(worker=lease,primary=disk))
        import Scripts.StructTrain.TimeLearner as namespace
        def module(name):
            full='Scripts.StructTrain.TimeLearner.'+name
            spec=importlib.util.spec_from_file_location(full,controls/(name+'.py'));value=importlib.util.module_from_spec(spec)
            sys.modules[full]=value;spec.loader.exec_module(value);setattr(namespace,name,value);return value
        for name in ('dendr_frequency','dendr_condition_requests','dendr_evaluation','dendr_variant_selection',
            'dendr_evaluation_lock','dendr_execution_profiles','dendr_remote_campaign','dendr_test_condition'):module(name)
        spec=importlib.util.spec_from_file_location('dendr_Test_execution_contracts',controls/'test_dendr_test_execution.py')
        tests=importlib.util.module_from_spec(spec);spec.loader.exec_module(tests)
        with (output/'tests.txt').open('x') as stream:
            tested=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        require(tested.testsRun==6 and tested.wasSuccessful() and not tested.skipped,'Test_execution_contracts_failed')
        locking=sys.modules['Scripts.StructTrain.TimeLearner.dendr_evaluation_lock']
        worker=sys.modules['Scripts.StructTrain.TimeLearner.dendr_test_condition'];joined=[]
        for job in q['Cal_job_ids']:
            sources=locking.sources_for_Cal(context,job);item=locking.frozen_entry(context,sources)
            request=dict(Cal_result=sources['Cal_result'],physical_model=sources['frozen_model'])
            model=worker.read_locked_model(context,item,request,main,lease)
            joined.append(dict(Cal_job_id=job,Cal_result=sources['Cal_result'],frozen_model=sources['frozen_model'],
                condition_id=item['selection_row']['condition_id'],model_revision=model['model_revision'],
                actual_positive_owned_Main_checked=True))
            main.heartbeat(lease['token'],ttl_seconds=600)
        require(source_closure(sdk)==before,'Test_execution_gate_SDK_changed')
        result=dict(kind='dendr_timelearner2_Test_execution_contract_admission',schema_version=1,
            execution='completed',validity='valid',tests=6,failures=0,errors=0,skipped=0,
            portable_Test_profiles=7,actual_retained_Cal_sources=joined,
            real_source_readers_inside_positive_owned_Main=True,source_unchanged=True,
            all_160_comparison_models_locked=False,Test_launched=False,native_model_calls=0,
            scientific_trains=0,scientific_verdict=None)
        write('result.json',result);reference=store(output/'result.json',context)
        published.mkdir();write_json_record(published/'admission.json.archive.json',reference,output_root=published)
        write('terminal.json',dict(**result,reference=reference))
    finally:
        if disk:volume.release(disk['token'],note='Test profile/source qualification retained; no model calls')
        if lease:main.release(lease['token'],note='Eight real Cal source readers closed; Test remains sealed')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('controls',type=Path);run(p.parse_args().controls)

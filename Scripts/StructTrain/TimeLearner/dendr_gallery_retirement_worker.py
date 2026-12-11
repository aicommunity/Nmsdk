"""One fixed gallery retirement qualification; no Native or DATA decoder."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest


def run(controls,mode):
    sys.dont_write_bytecode=True;controls=Path(controls);q=json.loads((controls/'request.json').read_bytes())
    worker=q.get('worker_host','M40')
    assert (q.get('schema_version',1)==1 and worker=='M40') or (
        q['schema_version']==2 and worker=='Worker4' and q['kind']=='dendr_timelearner2_gallery_retirement_request')
    base=Path('/home/user/dendr-timelearner2') if worker=='Worker4' else Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work')
    host=Path('/home/user/Nmsdk-experiments') if worker=='Worker4' else Path('/media/user/Data/TimeLearnerRefactor')
    assert sys.platform=='linux' and controls.parent==base/'controls' and controls.name==q['job_id']
    assert mode in ('dry','execute') and Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith(
        '/dendr-timelearner2-'+q['job_id']+'-'+mode+'.service')
    for name,sha in q['files'].items():assert hashlib.sha256((controls/name).read_bytes()).hexdigest()==sha
    sdk=base/'sdk/historical-python-support-20261207-a1';sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.native_evidence import load,require
    from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    before=source_closure(sdk)
    primary=ArchiveContext(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data'),'dendr-timelearner2',
        q['archive_id'],q['primary_storage_id'],'primary')
    replica=ArchiveContext(Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Data') if worker=='Worker4' else
        Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Data'),'dendr-timelearner2',
        q['archive_id'],q['replica_storage_id'],'replica')
    full='Scripts.StructTrain.TimeLearner.dendr_gallery_retirement'
    spec=importlib.util.spec_from_file_location(full,controls/'retirement.py');module=importlib.util.module_from_spec(spec)
    sys.modules[full]=module;spec.loader.exec_module(module)
    require(module.executor_layout(worker)==(base,host,replica.root),'gallery_retirement_bound_executor_layout')
    output=base/'readbacks'/(q['job_id']+'-'+mode);output.mkdir()
    published=primary.checked()/'runs'/q['job_id'];published.mkdir(exist_ok=True)
    try:
        if mode=='dry':
            main=Reservations.open_existing(host/'resource-reservations.sqlite3')
            lease=module.reserve_with_wait(main,'dtl2-'+q['job_id']+'-tests',[dict(path=str(output),access='write')],
                ttl_seconds=600,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=64*1024**2))
            try:
                temp=output/'temporary';temp.mkdir();tempfile.tempdir=str(temp)
                testspec=importlib.util.spec_from_file_location('gallery_retirement_contracts',controls/'tests.py')
                tests=importlib.util.module_from_spec(testspec);testspec.loader.exec_module(tests)
                result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromModule(tests))
                require(result.wasSuccessful() and result.testsRun==5 and not result.skipped,'gallery_retirement_contracts_not_passed')
                if 'admission-tests.py' in q['files']:
                    testspec=importlib.util.spec_from_file_location('gallery_admission_contracts',controls/'admission-tests.py')
                    tests=importlib.util.module_from_spec(testspec);testspec.loader.exec_module(tests)
                    result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromModule(tests))
                    require(result.wasSuccessful() and result.testsRun==4 and not result.skipped,'gallery_admission_contracts_not_passed')
            finally:main.release(lease['token'],note='Five actual Linux retirement contracts closed, including symbolic links')
            outcome=module.retire(primary,replica,base,host,q['source_job'],q['publication_job'],dry_run=True)
        else:
            ref=load(published/'dry.json.archive.json');dry=load(resolve(ref,primary));resolve(ref,replica)
            require(dry['execution']=='completed' and dry['validity']=='valid' and dry['source_unchanged'] and
                dry['outcome']['state']=='verified_no_deletion' and dry['contracts_passed']==5,
                'gallery_retirement_closed_dry_run_required')
            if 'admission-tests.py' in q['files']:
                require(dry.get('admission_contracts_passed')==4,'gallery_retirement_closed_admission_contracts_required')
            outcome=module.retire(primary,replica,base,host,q['source_job'],q['publication_job'],dry_run=False,
                expected_proof=dry['outcome']['proof'])
        require(source_closure(sdk)==before,'gallery_retirement_SDK_changed')
        end=dict(kind='dendr_timelearner2_gallery_retirement_qualification',mode=mode,execution='completed',validity='valid',
            source_unchanged=True,source_closure=before,outcome=outcome,contracts_passed=5,
            admission_contracts_passed=4 if 'admission-tests.py' in q['files'] else 0,native_model_calls=0)
        write_json_record(output/'terminal.json',end,output_root=output)
        # Metadata retention has its own existing quantity reservation.
        volume=Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3')
        disk=module.reserve_with_wait(volume,'dtl2-'+q['job_id']+'-'+mode+'-retain',
            [dict(path=str(primary.root/'objects'),access='write'),dict(path=str(published),access='write')],
            ttl_seconds=600,demands=dict(disk_bytes=64*1024**2))
        try:write_json_record(published/(mode+'.json.archive.json'),store(output/'terminal.json',primary),output_root=published)
        finally:volume.release(disk['token'],note='Gallery retirement qualification metadata retained')
    except BaseException as e:
        write_json_record(output/'failure.json',dict(error=repr(e),native_model_calls=0,automatic_retry=False),output_root=output)
        raise


if __name__=='__main__':run(sys.argv[1],sys.argv[2])

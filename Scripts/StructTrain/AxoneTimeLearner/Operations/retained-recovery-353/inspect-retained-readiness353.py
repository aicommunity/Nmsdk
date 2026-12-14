"""Diagnose the closed package350 namespace failure; no SDK write or admission."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import traceback
import zipfile

OWN=Path(r'C:\Projects\nmsdk-axone-control\retained-readiness353-source-01')
sys.dont_write_bytecode=True;sys.path.insert(0,str(OWN))
import retained_recovery353 as control

OUT=control.D/'Reviews/retained-readiness353-01'
RETAINED=control.D/'R31'
PUBLISH=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Readiness21\326-03')


def large_save(name,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    assert len(raw)<=64*1024**2
    with (OUT/name).open('xb') as stream:stream.write(raw)


def worker(b):
    state=dict(kind='axone_retained_namespace_diagnosis',complete=False,finished=False,
        models_executed=False,new_sdk_copied=False,retained_sdk_written=False,
        old_package_repacked=False,bundle_admitted=False,native21_started=False)
    try:
        own,policy=control.publication(b,OWN,__file__)
        assert policy['kind']=='axone_retained_readiness_namespace_diagnostic_protocol'
        assert policy['maximum_memory_bytes']==3*1024**3 and policy['maximum_wall_seconds']==7200
        control.closed_inputs(b,policy)
        row=policy['retained_manifest'];assert control.record(row['path'])=={k:row[k] for k in ('bytes','sha256')}
        expected=control.read(row['path'],64*1024**2)
        spec=importlib.util.spec_from_file_location('parallel353',OWN/'portable_parallel_inventory.py')
        parallel=importlib.util.module_from_spec(spec);spec.loader.exec_module(parallel)
        def progress(value):b.save(OUT/'progress.json',value)
        current=parallel.scan(RETAINED,progress=progress);large_save('current-namespace.json',current)
        added=sorted(set(current)-set(expected));missing=sorted(set(expected)-set(current))
        sizes=[name for name in set(current)&set(expected) if current[name][0]!=expected[name]['bytes']]
        state.update(expected_files=len(expected),current_files=len(current),added=added,missing=missing,size_changed=sorted(sizes),
            original_pre_archive_mtime_snapshot_retained=False)
        selected=set(added+sizes)
        selected.update(name for name in current if name.endswith(('/.git/index','/.git/config','/.git/shallow'))
                        or name in ('.git/index','.git/config','.git/shallow'))
        subset={name:parallel.digest(RETAINED/name,current[name]) for name in sorted(selected)}
        state['selected_metadata_content_changes']=[dict(path=name,expected=expected.get(name),current=value)
            for name,value in subset.items() if expected.get(name)!=value]
        if not added and not missing and not sizes:
            hashes=parallel.inventory(RETAINED,workers=8,progress=progress)
            large_save('current-retained-files.json',hashes)
            changed=[dict(path=name,expected=expected[name],current=value) for name,value in hashes.items() if expected[name]!=value]
            large_save('content-differences.json',changed)
            state.update(full_current_byte_comparison_performed=True,content_changed_files=len(changed),
                original_manifest_bytes_match=not changed,content_difference_preview=changed[:20])
        else:state['full_current_byte_comparison_performed']=False
        contents=control.read(PUBLISH/'contents.json',64*1024**2)
        with zipfile.ZipFile(PUBLISH/'readiness21.zip') as archive:
            members=archive.infolist();names=[r.filename for r in members]
            assert len(names)==len(set(names))==len(contents['files'])
            assert set(names)==set(contents['files'])
            assert all(r.file_size==contents['files'][r.filename]['bytes'] for r in members)
        assert parallel.scan(RETAINED)==current
        state.update(complete=True,closed_zip_central_directory_complete=True,closed_zip_members=len(names),
            closed_zip_payload_hashes_reverified=False,original_negative350_preserved=True,
            original_namespace_failure_not_promoted=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;b.save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    b=control.base()
    if sys.argv[1:]==['--worker']:return worker(b)
    assert not sys.argv[1:]
    own=control.read(OWN/'source.json');assert control.record(__file__)==own['entry_record']
    return control.run_owned(b,Path(__file__),control.C/'retained-readiness353-owner-01',OUT,
        control.D/'Reviews/retained-readiness353-job-01',memory=3*1024**3,wall=7200,maximum_bytes=128*1024**2)


if __name__=='__main__':raise SystemExit(main())

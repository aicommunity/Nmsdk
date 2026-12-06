"""Independently read the completed compiler output; never replay a compiler."""
import hashlib,json,os,socket,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='MINIPC';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
BASE=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
DEST=Path(r'C:\Projects\nmsdk-axone-tools\portable-msvc1440-264-01');TOOL=DEST/'toolkit'
SHARE=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Toolkits\peer-compiler264-01')
OUT=C/'peer-compiler264-completed-readback-01';REVIEW=C/'peer-compiler264-readback-checks-01'
sys.path[:0]=[str(BASE)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker

INPUTS={
    'owner':C/'peer-compiler264-owner-02/result.json',
    'syntax':C/'peer-compiler264-syntax-02/syntax.json',
    'job':C/'peer-compiler264-syntax-02/result.json',
    'request':C/'peer-compiler264-syntax-02/request.json',
    'limits':C/'peer-compiler264-syntax-02/limits-before-exec.json',
    'source':C/'peer-compiler264-source-02/source.json',
    'entry':C/'run-peer-compiler264-02.py',
    'package_pointer':SHARE/'package.json',
}
def read(path):return json.loads(Path(path).read_bytes())
def record(path):
    path=Path(path)
    with path.open('rb')as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=digest)
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def check_inputs(config):
    assert set(config['input_records'])==set(INPUTS)
    for name,path in INPUTS.items():assert record(path)==config['input_records'][name]
def natural(job):
    return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']

def worker(config):
    state=dict(kind='axone_peer_completed_compiler_independent_readback',complete=False,finished=False,
        compiler_executed_by_reader=False,models_executed=False,original_outer_job_accepted=False,
        unknown_descendant_role_inferred=False,full_build_admitted=False,native175_admitted=False)
    path=Path.cwd()/'verification.json';save(path,state)
    try:
        check_inputs(config);owner=read(INPUTS['owner']);syntax=read(INPUTS['syntax']);job=read(INPUTS['job'])
        assert owner['finished']and not owner['complete']and owner['owned_job']==job and owner['syntax']==syntax
        assert job['execution']=='descendants_remaining'and job['validity']=='valid'and job['returncode']==0
        assert job['all_processes_closed']and job['descendants_terminated']and job['reason']=='descendants_remaining'
        left,right=(job[name]for name in('job_pids_after_main_signal','descendants_at_main_exit'))
        for values in(left,right):assert values and all(type(pid)is int and pid>0 for pid in values)and len(values)==len(set(values))
        assert set(left)==set(right)
        assert syntax['finished']and syntax['complete']and syntax['returncode']==0 and syntax['private_toolkit_unchanged']
        assert syntax['syntax_translation_units_checked']==1 and not syntax['models_executed']and not syntax['full_SDK_compiled']
        assert not syntax['object_files_emitted']
        producer=read(INPUTS['source']);assert record(INPUTS['entry'])==producer['entry_record']
        request=read(INPUTS['request']);assert request['entry']==dict(path=str(INPUTS['entry']),size=producer['entry_record']['bytes'],sha256=producer['entry_record']['sha256'])
        assert request['arguments']==['--worker']and request['working_directory']==str(C/'peer-compiler264-syntax-02')
        assert request['memory_bytes']==3*1024**3 and request['maximum_processes']==16 and request['maximum_wall_seconds']==3600
        limits=read(INPUTS['limits']);assert limits['flags']==0x2208 and limits['memory_bytes']==3*1024**3 and limits['maximum_processes']==16
        pointer=read(INPUTS['package_pointer']);assert pointer==owner['package']and pointer['complete']and pointer['producer_commit']==producer['package_producer_commit']
        assert record(INPUTS['package_pointer'])==producer['package_pointer_record']
        assert record(DEST/'manifest.json')==record(SHARE/'manifest.json')==pointer['manifest']
        manifest=read(DEST/'manifest.json');protocol=manifest['protocol']
        assert manifest['producer_commit']==pointer['producer_commit']and protocol['compiler_only']and not protocol['runtime_execution_allowed']
        assert protocol['accepted_CPP_root']=='20d0252eea6d16dc0b40a67ff8b4486aeff6b057'
        assert protocol['accepted_pulse_commit']=='dac76e0d8e58ebc64d472ae2fe64af8a8ee04d8a'
        assert syntax['source_root']==protocol['accepted_CPP_root']and syntax['pulse_commit']==protocol['accepted_pulse_commit']
        assert protocol['compiler_version']=='14.40.33807'and protocol['windows_sdk_version']=='10.0.22621.0'
        rows={row['path']:row for row in manifest['files']};assert len(rows)==len(manifest['files'])==pointer['files']==20300
        assert len({name.casefold()for name in rows})==len(rows)
        assert not DEST.is_symlink()and not DEST.is_junction()and not TOOL.is_symlink()and not TOOL.is_junction()
        actual={}
        for item in TOOL.rglob('*'):
            assert not item.is_symlink()and not item.is_junction()
            if item.is_file():actual[item.relative_to(TOOL).as_posix()]=item
        assert set(actual)==set(rows),'private_toolkit_file_namespace_changed'
        total=0
        for name,item in actual.items():
            value=record(item);assert value=={k:rows[name][k]for k in('bytes','sha256')};total+=value['bytes']
        assert total==manifest['total_bytes']==pointer['total_bytes']==552753990
        compiler=TOOL/'compiler/bin/cl.exe';source=TOOL/'sdk/Libraries/Nmsdk-PulseLib/Core/NNeuronAxoneTimeLearner.cpp'
        assert syntax['compiler']==dict(path=str(compiler),**record(compiler))and record(compiler)==protocol['compiler_record']
        assert syntax['source']==dict(path=str(source),**record(source))
        identity=syntax['actual_compiler_process'];assert identity['pid']>0 and os.path.samefile(identity['executable'],compiler)
        creation=int(identity['creation_filetime']);assert int(job['process_times']['creation_filetime'])<creation<int(job['process_times']['exit_filetime'])
        expected=[]
        for argument in manifest['original_arguments']:
            for old,new in sorted(manifest['mappings'],key=lambda row:len(row[0]),reverse=True):
                target=TOOL/new;argument=argument.replace(old,str(target)).replace(old.replace('\\','/'),target.as_posix())
            expected.append(argument)
        assert syntax['arguments']==expected and '/Zs'in expected
        assert syntax['include']==';'.join(str(TOOL/name)for name in manifest['include_order'])
        for item in (C/'peer-compiler264-syntax-02').rglob('*'):
            assert not item.is_file()or item.suffix.lower()not in('.obj','.exe','.pdb')
        check_inputs(config)
        state.update(complete=True,files_verified=len(rows),total_bytes_verified=total,compiler_returncode=0,
            source_root=protocol['accepted_CPP_root'],pulse_commit=protocol['accepted_pulse_commit'],
            actual_compiler_process=identity,source=syntax['source'],compiler=syntax['compiler'],
            original_failure_preserved=True,original_descendants=job['descendants_at_main_exit'],
            source_only_result_accepted=True,source_producer_commit=config['producer_commit'],input_records=config['input_records'])
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(path,state);return 0 if state['complete']else 1

def main():
    config=read(C/'peer-compiler264-readback-source-01/source.json');own=Path(__file__);assert record(own)==config['entry_record']
    if sys.argv[1:]==['--worker']:return worker(config)
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir()
    state=dict(kind='axone_peer_completed_compiler_readback_owner',complete=False,finished=False,
        compiler_executed_by_reader=False,models_executed=False,original_outer_job_accepted=False)
    save(OUT/'result.json',state)
    try:
        check_inputs(config)
        with OwnedWorker(python=sys.executable,entry=own,arguments=['--worker'],output=REVIEW,memory_bytes=1024**3,
            maximum_processes=8,maximum_wall_seconds=3600)as worker_job:job=worker_job.wait()
        state['owned_job']=job;save(OUT/'result.json',state)
        proof=read(REVIEW/'verification.json');state['verification']=proof;assert natural(job)and proof['finished']and proof['complete']
        state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())

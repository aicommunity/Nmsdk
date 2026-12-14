"""Bind accepted P7 source roles and measure the full first-build source scope.

No compiler, SDK construction, source materialization or model execution.
Whole historical Scripts-tree identity is replaced by the actual qualified
dependency records, never by a fabricated positive historical publication.
"""
import ast
import hashlib
import importlib.util
import os
from pathlib import Path, PurePosixPath
import shutil
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'p7-build446-source-01'
OWNER = C/'p7-build446-owner-01'
OUT = D/'Reviews/p7-build446-inputs-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN),str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure

MIB,GIB = 1024**2,1024**3
PREFIX = 'Scripts/StructTrain/AxoneTimeLearner/'


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and type(job['returncode']) is int and
            job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref, maximum=MIB):
    assert record(ref['path']) == {k:ref[k] for k in ('bytes','sha256')}
    return read(ref['path'],maximum)


def declaration():
    own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    packet = own['packet_verification'];assert record(OWN/packet['name']) == {k:packet[k] for k in ('bytes','sha256')}
    checked = read(OWN/packet['name'])
    assert checked['complete'] and not checked['project_code_or_tests_executed'] and not checked['builds_or_models_executed']
    assert all(r['all_selected_objects_present'] and not r['alternates_or_remotes_used'] for r in checked['checks'])
    for package in own['packs']:
        path = OWN/package['name'];assert record(path) == {k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode == 0,done.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name'];assert record(path) == {k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes() == git(GIT,CACHE,'show',row.get('source_commit',own['root_commit'])+':'+row['workspace_path'])
        if path.suffix == '.py':ast.parse(path.read_bytes(),filename=str(path))
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    p = read(OWN/'protocol.json')
    assert p['kind'] == 'axone_full_P7_actual_build_inputs_and_quotas' and p['schema_version'] == 1
    assert p['models_allowed'] is p['compiler_allowed'] is p['sdk_creation_allowed'] is False
    assert p['limits'] == dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)
    return own,p


def source_record(own,name):
    raw = git(GIT,CACHE,'show',own['root_commit']+':'+name)
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def qualified_source(own,p):
    accepted = p['accepted437'];owner = bound(accepted['owner']);proof = bound(accepted['proof'])
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and proof['complete']
    assert owner['verification'] == accepted['proof']
    assert proof['source_tests'] == dict(tests_run=22,failures=0,errors=0,skipped=0)
    assert proof['producer_root'] == accepted['producer_root'] and proof['legacy410_and_physical_artifact_guards_retained']
    delta = bound(proof['production_delta']);assert delta['complete'] and delta['current_root'] == accepted['producer_root']
    assert len(delta['records']) == 77 and delta['full35602_byte_and_oid_loops_retained']
    records = {}
    for name,expected in delta['records'].items():
        actual = source_record(own,name);assert actual == expected,'qualified_dependency_changed:'+name
        records[name] = actual
    for short in ('full_bound_p7_build.py','full_bound_p7_artifacts.py'):
        name = PREFIX+short;actual = source_record(own,name)
        old = git(GIT,CACHE,'show',accepted['producer_root']+':'+name)
        assert actual == dict(bytes=len(old),sha256=hashlib.sha256(old).hexdigest())
        records[name] = actual
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Scripts/StructTrain/TimeLearner').decode().strip() == delta['unchanged_TimeLearner_scripts_tree']
    return dict(complete=True,accepted437=accepted,qualified_dependency_records=records,
                whole_Scripts_tree_identity_claimed=False,old_suites_repeated=False)


def measured_source_scope(repository,commit,scope):
    raw = git(GIT,repository,'ls-tree','-r','-l','-z',commit,'--',scope)
    assert 0 < len(raw) <= 16*MIB
    names=set();total=0;maximum=0
    for item in raw.split(b'\0'):
        if not item:continue
        header,name = item.split(b'\t',1);mode,kind,oid,size = header.decode('ascii').split()
        name = name.decode('utf-8');path = PurePosixPath(name)
        assert name.startswith(scope+'/') and not path.is_absolute() and '..' not in path.parts
        assert '\\' not in name and ':' not in name and name not in names
        assert mode in ('100644','100755') and kind == 'blob' and len(oid) == 40
        length=int(size);assert 0 <= length <= MIB
        names.add(name);total+=length;maximum=max(maximum,length)
    assert names
    return dict(scope=scope,commit=commit,files=len(names),bytes=total,maximum_file_bytes=maximum,
                measured_from_actual_Git_object_sizes=True)


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(complete=False,models_executed=False,compiler_executed=False,sdk_created=False,
               scientific_P7_admitted=False,old_suites_repeated=False)
    try:
        own,p=declaration();before=source_closure(SDK)
        assert before['root']['head'] == p['compiled_base_root']
        assert {name:before[name]['head'] for name in p['compiled_library_links']} == p['compiled_library_links']
        source=qualified_source(own,p);save(OUT/'qualified-source-records.json',source)
        reader=bound(p['published445']['proof']);reader_owner=bound(p['published445']['owner'])
        assert reader_owner['finished'] and reader_owner['complete'] and natural(reader_owner['owned_job'])
        assert reader_owner['verification'] == p['published445']['proof'] and reader['complete']
        assert reader['all_actual_Git_blob_bytes_read_back'] and reader['all_physical_source_bytes_unchanged']
        assert reader['configuration_files'] == 35602 and reader['configuration_source_bytes'] == 128878126
        assert reader['partial_numeric_parents'] == 10 and not reader['scientific_P7_admitted']
        p7='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7'
        tree=git(GIT,CACHE/'Bin','rev-parse',own['bin_commit']+':'+p7).decode().strip()
        assert tree == git(GIT,CACHE/'Bin','rev-parse',reader['published_bin']+':'+p7).decode().strip()
        assert source_record(own,PREFIX+'native_test_extension.py') == p['qualified_builder_record']
        spec=importlib.util.spec_from_file_location('measured446_common',OWN/'p7_common_corpus.py')
        common=importlib.util.module_from_spec(spec);spec.loader.exec_module(common)
        old_helper=Path(r'C:\Projects\nmsdk-axone-control\native-extension373-source-01\native_test_extension.py')
        assert record(old_helper) == p['compiler_lifecycle_helper_record']
        compiler=common.compiler_core_unchanged((OWN/'builder.py').read_bytes(),old_helper.read_bytes())
        scopes=[measured_source_scope(CACHE/'Bin',own['bin_commit'],name) for name in common.SCOPES]
        scopes.append(measured_source_scope(CACHE,p['frozen_test_source']['root_commit'],'Tests/Integration'))
        assert git(GIT,CACHE,'rev-parse',p['frozen_test_source']['root_commit']+':Tests/Integration').decode().strip() == p['frozen_test_source']['tree_oid']
        total=sum(row['bytes'] for row in scopes);assert total <= 512*MIB
        assert shutil.disk_usage(C.parent).free >= 1536*MIB and shutil.disk_usage(D).free >= 64*GIB
        quota=dict(complete=True,source_scopes=scopes,measured_common_source_bytes=total,source_budget_bytes=512*MIB,
                   combined_build_and_source_budget_bytes=GIB,remaining_build_budget_bytes=GIB-total,
                   future_compiler_output_size_known=False,conditions_removed_to_fit=False,
                   existing_10000_member_materializer_inadequate=True,
                   required_materialization='bounded declared OID reads for all members; no Git archive traversal')
        save(OUT/'actual-source-quotas.json',quota)
        assert source_closure(SDK) == before
        state.update(complete=True,producer_root=own['root_commit'],bin_commit=own['bin_commit'],
                     actual_source_qualification_complete=True,qualified_dependency_records=79,
                     prior_compiler_execution_core_unchanged=compiler,actual_source_quotas=quota,
                     source434=reader['source434'],derivative436=reader['derivative436'],
                     actual35602_Git_readback=p['published445'],unchanged_published_P7_tree=tree,
                     compiled_sdk_unchanged=True,first_build_and_execution_SDK_still_required=True,
                     scientific_conditions=16740,groups=1674,parent_bindings=310,partial_numeric_parents=10)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    assert not sys.argv[1:]
    own=read(OWN/'source.json');assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(complete=False,finished=False,models_executed=False,scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'p7-build446-job-01',
                         **read(OWN/'protocol.json')['limits']) as owned:
            job=owned.wait()
        state['owned_job']=job
        if (OUT/'verification.json').is_file():
            state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete']=natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':raise SystemExit(main())

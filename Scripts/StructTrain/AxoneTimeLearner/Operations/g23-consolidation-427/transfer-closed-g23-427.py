"""Inventory/preserve/publish the original closed group23; never run a model.

Large data travel only between the two SSH endpoints. No credential, mapping,
frozen SDK, existing claim or original process is modified by this program.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import socket
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
NAME='peer-main-b80d969b-g23-n08-01'
LOCAL=Path(r'C:\Projects\nmsdk-axone-staging')/NAME
ATTEMPTS=tuple('peer-main-b80d969b-'+str(n)+'-01' for n in range(230,240))
MIB=1024**2


def record(path):
    path=Path(path);first=path.stat()
    assert path.is_file() and not path.is_symlink() and not path.is_junction()
    with path.open('rb') as stream:value=dict(bytes=first.st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())
    last=path.stat();assert (first.st_ino,first.st_size,first.st_mtime_ns)==(last.st_ino,last.st_size,last.st_mtime_ns)
    return value


def read(path,maximum=MIB):
    path=Path(path);assert path.stat().st_size<=maximum
    raw=path.read_bytes();assert len(raw)<=maximum
    return json.loads(raw)


def save(path,value,maximum=MIB):
    raw=(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    assert len(raw)<=maximum
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())


def bounded(ref,maximum=MIB):
    assert record(ref['path'])=={key:ref[key] for key in ('bytes','sha256')}
    return read(ref['path'],maximum)


def regular_tree(root,maximum_files=250000):
    root=Path(root);assert root.is_dir() and root.resolve(strict=True)==root
    rows={}
    for path in root.rglob('*'):
        assert not path.is_symlink() and not path.is_junction()
        if path.is_file():
            name=path.relative_to(root).as_posix();assert len(rows)<maximum_files
            rows[name]=record(path)
        else:assert path.is_dir()
    return rows


def relative(root,name):
    assert type(name) is str and name and '\\' not in name and ':' not in name
    path=PurePosixPath(name);assert not path.is_absolute() and all(p not in ('','.','..') for p in name.split('/'))
    result=Path(root)/name
    for parent in result.parents:
        if parent==Path(root).parent:break
        if parent.exists():assert parent.resolve(strict=True)==parent and not parent.is_symlink() and not parent.is_junction()
    return result


def source_inventory(policy,out):
    assert socket.gethostname().upper()=='MINIPC'
    assert record(policy['original_science234_entry']['path'])=={key:policy['original_science234_entry'][key] for key in ('bytes','sha256')}
    group=bounded(policy['original_group_result'])
    assert group['kind']=='axone_peer_main_group_execution' and group['group_ordinal']==23 and group['execution_node']=='MINIPC'
    assert group['complete'] is True and group['finished'] is True and group['all_owned_worker_jobs_closed'] is True
    assert group['archive_drive']['released'] is True and group['group_result']['all_workers_completed'] is True
    assert group['group_result']['all_owned_worker_jobs_closed'] is True
    trees={};total=0
    for name in ATTEMPTS:
        root=LOCAL/'NativeChecks'/name;verdict=read(root/'result.json');job=read(root/'native-gate/process/result.json')
        identity=read(root/'native-gate/process/owned-process.json')
        assert verdict['complete'] is True and verdict['native_checks_passed'] is True
        assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0
        assert job['all_processes_closed'] is True and job['descendants_terminated'] is False
        assert job['process_times']['creation_filetime']==identity['creation_filetime']
        assert int(job['process_times']['exit_filetime'])>int(identity['creation_filetime'])
        rows=regular_tree(root);trees['native/'+name]=dict(source_root=str(root),files=rows)
        total+=sum(row['bytes'] for row in rows.values())
        assert total<=policy['maximum_transfer_bytes']
    names=['result.json','memory-before.json',*[name+'-runtime.json' for name in policy['condition_ids']]]
    assert {p.name for p in LOCAL.iterdir() if p.is_file()}==set(names)
    trees['group']=dict(source_root=str(LOCAL),files={name:record(LOCAL/name) for name in names})
    trees['registry']=dict(source_root=str(C/NAME),files=regular_tree(C/NAME))
    total=sum(row['bytes'] for tree in trees.values() for row in tree['files'].values())
    assert total<=policy['maximum_transfer_bytes']
    assert bounded(policy['original_group_result'])==group
    value=dict(kind='axone_original_closed_g23_transfer_inventory',schema_version=1,group_name=NAME,
        condition_ids=policy['condition_ids'],trees=trees,total_bytes=total,
        total_files=sum(len(tree['files']) for tree in trees.values()),models_executed_by_inventory=False,
        original_observation_values_modified=False,original_group_record=policy['original_group_result'])
    save(out/'source-inventory.json',value,32*MIB)
    return dict(complete=True,inventory=dict(path=str(out/'source-inventory.json'),**record(out/'source-inventory.json')),
        files=value['total_files'],bytes=total,original_native_cases=10,models_executed=False)


def source_manifest(policy):
    owner=bounded(policy['source_audit_owner']);proof=bounded(policy['source_audit_proof'])
    descriptor=bounded(policy['source_audit_descriptor'])
    identity=bounded(policy['source_audit_identity']);request=bounded(policy['source_audit_request'])
    job=owner['owned_job']
    assert owner['complete'] is True and owner['finished'] is True and proof['complete'] is True and proof['finished'] is True
    assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0
    assert job['all_processes_closed'] is True and job['descendants_terminated'] is False
    assert owner['models_executed'] is False and proof['models_executed'] is False
    assert job['job_name']==identity['job_name']==request['job_name']
    assert job['process_times']['creation_filetime']==identity['creation_filetime']
    assert int(job['process_times']['exit_filetime'])>int(identity['creation_filetime'])
    assert request['entry']==dict(path=str(C/'transfer-closed-g23-427.py'),size=descriptor['entry_record']['bytes'],sha256=descriptor['entry_record']['sha256'])
    assert request['arguments']==['--mode','source','--source-directory',str(C/'g23-transfer427-source-source-01'),'--worker']
    assert request['memory_bytes']==512*MIB and request['maximum_processes']==16 and request['maximum_wall_seconds']==14400
    assert request['python']['path']==identity['executable']==r'C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe'
    assert {key:owner['verification'][key] for key in ('bytes','sha256')}=={key:policy['source_audit_proof'][key] for key in ('bytes','sha256')}
    assert {key:proof['inventory'][key] for key in ('bytes','sha256')}=={key:policy['source_inventory'][key] for key in ('bytes','sha256')}
    manifest=bounded(policy['source_inventory'],32*MIB)
    assert manifest['kind']=='axone_original_closed_g23_transfer_inventory' and manifest['schema_version']==1
    assert manifest['group_name']==NAME and manifest['condition_ids']==policy['condition_ids']
    assert set(manifest['trees'])=={'group','registry',*('native/'+name for name in ATTEMPTS)}
    assert manifest['total_bytes']<=policy['maximum_transfer_bytes'] and manifest['models_executed_by_inventory'] is False
    return manifest


def target_volume():
    sdk=C.parent/'nmsdk-axone-sdks/686dbaf1';sys.path.insert(0,str(sdk))
    path=sdk/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py'
    spec=importlib.util.spec_from_file_location('closed_g23_original_volume_guard',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.root_identity(D,'7d37d9df-beda-4bdd-9cc2-7068e364f154')


def target_audit(policy,out):
    assert socket.gethostname().upper()=='AQUA3060'
    target_volume()
    manifest=source_manifest(policy);assert not (D/'Experiments'/NAME/'result.json').exists()
    retained=D/'Reviews/closed-g23-transfer427-retained-01';assert not retained.exists()
    differences=[];matched=0
    for name in ATTEMPTS:
        assert not (D/'Seals'/name/'pointer.archive.json').exists(),'sealed_native_must_not_change'
        root=D/'NativeChecks'/name;expected=manifest['trees']['native/'+name]['files']
        if not root.exists():continue
        actual=regular_tree(root);assert set(actual)<=set(expected),'unexpected_destination_members'
        for member,row in actual.items():
            if row==expected[member]:matched+=1;continue
            src=relative(root,member);dst=relative(retained,'native/'+name+'/'+member)
            assert src.resolve(strict=True)==src and src.is_relative_to(D/'NativeChecks'/name)
            assert dst.is_relative_to(retained) and not dst.exists()
            assert record(src)==row
            dst.parent.mkdir(parents=True,exist_ok=True)
            assert dst.parent.resolve(strict=True)==dst.parent
            os.replace(src,dst)
            assert record(dst)==row
            differences.append(dict(original_path=str(src),retained_path=str(dst),original_copy=row,expected=expected[member]))
    return dict(complete=True,matching_existing_files=matched,retained_mismatching_partial_files=differences,
        preserved_bytes=sum(row['original_copy']['bytes'] for row in differences),source_inventory=policy['source_inventory'],
        no_sealed_native_changed=True,models_executed=False)


def publish(policy,out):
    assert socket.gethostname().upper()=='AQUA3060'
    target_volume()
    manifest=source_manifest(policy);incoming=D/'Reviews/closed-g23-transfer427-incoming-01'
    for name in ATTEMPTS:
        assert not (D/'Seals'/name/'pointer.archive.json').exists(),'already_finalized_no_publish_retry'
        assert regular_tree(D/'NativeChecks'/name)==manifest['trees']['native/'+name]['files']
    assert regular_tree(incoming/'group')==manifest['trees']['group']['files']
    assert regular_tree(incoming/'registry')==manifest['trees']['registry']['files']
    group=read(incoming/'group/result.json')
    assert record(incoming/'group/result.json')=={key:manifest['original_group_record'][key] for key in ('bytes','sha256')}
    assert group['complete'] is True and group['finished'] is True and group['all_owned_worker_jobs_closed'] is True
    central=D/'Experiments'/NAME;assert not central.exists();central.mkdir()
    shutil.copytree(incoming/'registry',central/'registry')
    for member in manifest['trees']['group']['files']:
        if member!='result.json':shutil.copy2(incoming/'group'/member,central/member)
    assert regular_tree(central/'registry')==manifest['trees']['registry']['files']
    for member,row in manifest['trees']['group']['files'].items():
        if member!='result.json':assert record(central/member)==row
    assert record(policy['source_inventory']['path'])=={key:policy['source_inventory'][key] for key in ('bytes','sha256')}
    temp=central/'result.json.pending427';shutil.copy2(incoming/'group/result.json',temp)
    assert record(temp)==manifest['trees']['group']['files']['result.json']
    os.replace(temp,central/'result.json')
    return dict(complete=True,published_to_original_queue=True,central_result=dict(path=str(central/'result.json'),**record(central/'result.json')),
        full_received_inventory_equal=True,source_inventory=policy['source_inventory'],original_native_cases=10,
        original_queue_restarted=False,models_executed=False,independent_scientific_reading_still_required=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('source','target','publish'),required=True)
    parser.add_argument('--source-directory',type=Path,required=True);parser.add_argument('--worker',action='store_true')
    args=parser.parse_args();own=args.source_directory.resolve(strict=True)
    assert own.parent==C and own.name=='g23-transfer427-'+args.mode+'-source-01'
    declaration=read(own/'source.json');assert record(__file__)==declaration['entry_record']
    assert record(own/'protocol.json')==declaration['policy_record']
    policy=read(own/'protocol.json')
    assert policy['kind']=='axone_original_closed_g23_transfer_protocol' and policy['schema_version']==1
    assert policy['group_name']==NAME and policy['models_allowed'] is False and policy['compiler_allowed'] is False
    assert policy['maximum_transfer_bytes']==100*1024**3 and len(set(policy['condition_ids']))==10
    prefix='g23-transfer427-'+args.mode
    output=(C if args.mode=='source' else D/'Reviews')/(prefix+'-01')
    if args.worker:
        output.mkdir(exist_ok=False);state=dict(complete=False,models_executed=False,compiler_executed=False)
        try:state.update({'source':source_inventory,'target':target_audit,'publish':publish}[args.mode](policy,output))
        except Exception:state['error']=traceback.format_exc()
        state['finished']=True;save(output/'verification.json',state)
        return 0 if state['complete'] else 1
    node=socket.gethostname().upper();assert node in ('MINIPC','AQUA3060')
    sdk=C.parent/'nmsdk-axone-sdks'/('b80d969b' if node=='MINIPC' else '686dbaf1')
    sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    owner=C/(prefix+'-owner-01');owner.mkdir(exist_ok=False);state=dict(complete=False,models_executed=False,compiler_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--mode',args.mode,'--source-directory',str(own),'--worker'],
            output=C/(prefix+'-job-01'),memory_bytes=512*MIB,maximum_processes=16,maximum_wall_seconds=14400) as job:
            result=job.wait()
        state['owned_job']=result
        if (output/'verification.json').is_file():
            state['verification']=dict(path=str(output/'verification.json'),**record(output/'verification.json'))
            state['complete']=read(output/'verification.json')['complete'] and result['execution']=='completed' and result['validity']=='valid' and \
                result['returncode']==0 and result['all_processes_closed'] and not result['descendants_terminated']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(owner/'result.json',state)
    print(json.dumps(dict(complete=state['complete'],mode=args.mode,models_executed=False)))
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())

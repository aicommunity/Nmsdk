"""Generate bounded real-control declarations from exact Git blobs on .15."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from .main_capacity import DiskCapacity,record
from .windows_group_reservation import need

BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
SOURCE_PLAN=BASE+'P5/native-group-control-source-v1/plan.json'
RUNTIME_PLAN=BASE+'P5/native-group-control-v1/plan.json'
PROTOCOL=BASE+'protocols/P5-local-m4-observer-control-v3.json'
CAPACITY=Path(r'C:\Projects\nmsdk-axone-control\native-group-control-primary-capacity-v1')


def encoded(value): return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def generate(objects,commit,data,output,git,own,*,ten_workers=False,source_branch=None):
    source_plan=BASE+'P5/native-group-ten-control-source-v1/plan.json' if ten_workers else SOURCE_PLAN
    runtime_plan=BASE+'P5/native-group-ten-control-v1/plan.json' if ten_workers else RUNTIME_PLAN
    capacity_directory=CAPACITY.with_name('native-group-ten-control-primary-capacity-v1') if ten_workers else CAPACITY
    capacity_bytes=(64 if ten_workers else 32)*1024**3
    branch='work/axone_timelearner/74-ten-worker-control' if ten_workers else 'work/axone_timelearner/58-native-group-control'
    if source_branch is not None:
        import re
        need(ten_workers and type(source_branch) is str and
             re.fullmatch(r'work/axone_timelearner/[a-z0-9-]+',source_branch),'native_control_source_branch')
        branch=source_branch
    git(objects,'merge-base','--is-ancestor',commit,'origin/'+branch)
    modules={name:git(objects,'ls-tree',commit,name).decode().split()[2] for name in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
    for name in modules:
        git(objects/name,'fetch','--quiet','--no-recurse-submodules','origin',branch)
    def location(name):
        for prefix,head in modules.items():
            if name.startswith(prefix+'/'): return objects/prefix,head,name[len(prefix)+1:]
        return objects,commit,name
    def blob(name):
        repo,head,path=location(name); return git(repo,'show',head+':'+path)
    count=10 if ten_workers else 3
    plan=deepcopy(json.loads(blob(source_plan))); previous=json.loads(blob(BASE+'protocols/P5-local-m4-observer-control-v2.json'))
    need(plan['runtime_execution_allowed'] is False and plan['case_ids']==['serial_0',*['parallel_'+str(i) for i in range(count)]] and
         plan['M']==4 and plan['control_target_span_ms']==25 and plan['windows_per_case']==9,'native_control_source_plan')
    marker=json.loads((data/'archive.root.json').read_bytes())
    pool=DiskCapacity(capacity_directory) if capacity_directory.exists() else DiskCapacity.create(capacity_directory,data,marker['archive_id'],marker['volume_serial'],capacity_bytes)
    need(pool.capability['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and
         pool.capability['volume_serial']=='CC129017' and Path(pool.capability['disk_root']).resolve(strict=True)==data and
         pool.capability['capacity_bytes']==capacity_bytes,'native_control_primary_capacity')
    names={r['workspace_path'] for r in previous['source_records']}|set(own)|{source_plan}
    groups={}
    for name in sorted(names):
        repo,head,relative=location(name); groups.setdefault((repo,head),[]).append((name,relative))
    records=[]
    for (repo,head),entries in groups.items():
        raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+relative+'\n' for _,relative in entries).encode()); offset=0
        for name,relative in entries:
            end=raw.index(b'\n',offset); header=raw[offset:end].split()
            need(len(header)==3 and header[1]==b'blob','native_control_declared_source_missing')
            size=int(header[2]); content=raw[end+1:end+1+size]; offset=end+size+2
            need(len(content)==size and raw[offset-1:offset]==b'\n','native_control_declared_source_truncated')
            canonical=content.replace(b'\r\n',b'\n')
            records.append({'workspace_path':name,'canonical_lf_bytes':len(canonical),
                            'canonical_lf_sha256':hashlib.sha256(canonical).hexdigest()})
    plan.update(kind='axone_native_group_control_plan',runtime_execution_allowed=True)
    plan_raw=encoded(plan)
    records.append({'workspace_path':runtime_plan,'canonical_lf_bytes':len(plan_raw),
                    'canonical_lf_sha256':hashlib.sha256(plan_raw).hexdigest()})
    recipe=deepcopy(previous); recipe.update(protocol_id='P5-local-m4-observer-control-v3',previous_protocol_id=previous['protocol_id'],
        execution_limits=plan['execution_limits'],capacity_case_id='native_group_m4_control',
        archive_id=marker['archive_id'],data_root=str(data),
        capacity_policy={'registry_directory':str(pool.directory),'capability_record':record(pool.directory/'capability.json')},
        external_data_inputs=[{'name':'archive_marker','path':str(data/'archive.root.json'),**record(data/'archive.root.json')},
            {'name':'group_control_capacity_policy','path':str(pool.directory/'capability.json'),**record(pool.directory/'capability.json')}],
        source_records=sorted(records,key=lambda r:r['workspace_path']),
        qualification_scope='one_serial_and_'+str(count)+'_parallel_identical_M4_controls_not_independent_training_replicates')
    generated={runtime_plan:plan_raw,PROTOCOL:encoded(recipe)}
    need(all(len(raw)<=1024**2 for raw in generated.values()),'native_control_git_file_limit')
    for name,raw in generated.items():
        path=output/name; path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(raw)
    return {'models_executed':False,'native_build_started':False,'generated':[
        {'workspace_path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for name,raw in generated.items()],
        'declared_cpp_cases':count+1,'parallel_workers':count,'windows_per_case':9,'capacity_capability':record(pool.directory/'capability.json')}

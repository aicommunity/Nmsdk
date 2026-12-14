"""P1 frozen source, bound condition, primary claim and completed-capture checks."""
from __future__ import annotations
from contextlib import contextmanager,redirect_stdout
import io
import os
from pathlib import Path
import re
import socket
import sys
from types import SimpleNamespace
import xml.etree.ElementTree as ET
from . import conduction_runtime as r
from . import conduction_primary_claim as claims
from . import conduction_group_admission as admission
from .main_capacity import DiskCapacity,record
from .windows_group_reservation import private

h=r.h;GIB=r.control.GIB;META=128*1024**2;MARGIN=4*1024**2
GROUP_KIND='axone_conduction_native_group_execution'

def tree_bytes(paths):
    seen=set();total=0
    for path in paths:
        path=Path(path).absolute()
        if not path.exists():continue
        for item in ([path] if path.is_file() else path.rglob('*')):
            h.need(not item.is_symlink() and not item.is_junction(),'conduction_metadata_reparse')
            resolved=item.resolve(strict=True)
            if resolved not in seen and item.is_file():total+=item.stat().st_size
            seen.add(resolved)
    return total

def guard_reason(used,free,minimum):
    if used>=META-MARGIN:return 'conduction_metadata_threshold'
    if free<minimum:return 'conduction_minimum_free_disk'
    return None

@contextmanager
def exclusive_dispatch(path):
    import msvcrt
    with Path(path).open('a+b') as f:
        f.seek(0)
        if not f.read(1):f.write(b'\0');f.flush()
        f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        try:yield
        finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)

def context(a,*,recheck=True):
    h.need(socket.gethostname().upper()=='AQUA3060' and type(a.root_commit) is str and
        re.fullmatch('[0-9a-f]{40}',a.root_commit),'conduction_server_exact_source')
    source=private(a.source_root);data=private(a.data_root)
    env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never')
    env['PATH']=str(Path(r.control.GIT).parent)+os.pathsep+env.get('PATH','');os.environ['PATH']=env['PATH']
    h.need(r.control._git(source,'rev-parse','HEAD')==a.root_commit and
        not r.control._git(source,'status','--porcelain','--untracked-files=all'),'conduction_clean_frozen_source')
    index=h.read(source/(r.DIRECTORY+'conditions.json'));recipe=h.read(source/r.PROTOCOL)
    source_ids={v['id'] for v in r.e.cases(source)}
    h.need(index.get('kind')=='axone_conduction_operating_envelope_runtime_index' and
        index.get('protocol_id')==r.PROTOCOL_ID and index.get('conditions')==468 and
        set(index['configurations'])==set(recipe['bound_condition_ids'])==source_ids and a.condition_id in source_ids and
        index.get('native_group_sizes')==[10]*46+[8],'conduction_full_bound_inventory')
    ref=index['configurations'][a.condition_id]
    h.need(r.e.source_record(source,ref['workspace_path'])==ref and ref in recipe['source_records'],
        'conduction_runtime_config_changed_or_undeclared')
    config=h.read(source/ref['workspace_path']);limits=config['execution_limits']
    r.condition_valid(recipe,config,r.e.PREFIX+a.condition_id,limits['maximum_memory_bytes'],limits['maximum_wall_seconds'])
    original=r.source_condition(source,config)
    seal=h.load('conduction_execution_archive',source/(h.SCRIPTS+'Seal-Server15Attempt.py'))
    data,marker,_=seal.root_identity(data,h.ARCHIVE)
    h.need(config['archive_id']==h.ARCHIVE and private(config['data_root'])==data and
        Path(config['dispatch_claim_directory'])==r.CLAIMS,'conduction_bound_data_and_claims')
    ctl,trees=r.recheck(source,a.root_commit,data,config,seal) if recheck else (None,None)
    pool=DiskCapacity(config['capacity_policy']['registry_directory'])
    h.need(record(pool.directory/'capability.json')==config['capacity_policy']['capability_record'] and
        pool.capability['storage_id']==h.ARCHIVE and pool.capability['volume_serial']==marker['volume_serial'] and
        private(pool.capability['disk_root'])==data,'conduction_bound_capacity')
    attempt='p1oe-'+a.root_commit[:8]+'-'+str(sorted(source_ids).index(a.condition_id)).zfill(3)+'-01'
    cpp=r.e.source_record(source,'Tests/Integration/Libraries/Test_PulseLib_AxoneBurstDiagnostic.cpp')['canonical_lf_sha256']
    return SimpleNamespace(source=source,data=data,config=config,index=index,recipe=recipe,original=original,
        seal=seal,pool=pool,env=env,attempt=attempt,trees=trees,cpp=cpp,control_admission=ctl)

def claim(c,root,*,acquire=False):
    return (claims.acquire if acquire else claims.existing)(r.CLAIMS,c.original,c.trees,c.cpp,root,c.attempt)

def verified_native(c,path,root):
    pointer=h.verified_pointer(c.data,path,c.seal,True);gate=h.member(c.data,pointer['attempt_relative'])
    verdict=h.read(gate/'result.json');protocol=h.read(gate/'source-protocol.json');selected=r.e.PREFIX+c.config['id']
    h.need(pointer['attempt_relative']=='NativeChecks/'+c.attempt and verdict['expected_cases']==1 and
        verdict['selected_test_id']==selected and protocol['kind']==r.CONTRACT and protocol['protocol_id']==r.PROTOCOL_ID and
        selected in protocol['expected_test_ids'] and h.read(gate/'main-condition.json')==c.config,
        'conduction_native_scope_or_config_changed')
    tests=list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
    h.need(len(tests)==1 and tests[0].get('classname')+'.'+tests[0].get('name')==selected and
        tests[0].get('status')=='run' and tests[0].get('result')=='completed' and
        not list(tests[0].iter('failure')) and not list(tests[0].iter('skipped')),'conduction_native_xml')
    native=dict(pointer=pointer,pointer_path=Path(path).resolve(strict=True),gate=gate,protocol=protocol)
    source,declared=h.checked_source(native)
    h.need(source==c.source and h.read(gate/'runtime.json')['source_closure']['root']['head']==root,
        'conduction_native_frozen_source_changed')
    from .native_input_bundle import verify_gate
    if (gate/'external-inputs.bundle.json').exists():verify_gate(gate)
    before=h.read(gate/'native-group-admission-before.json');after=h.read(gate/'native-group-admission-after.json')
    h.need(before==after and before['execution_scope']==admission.SCOPE and before['case_id']==c.config['id'] and
        before['scientific_condition_admitted'] is True and before['scientific_execution_authorized'] is True and
        before['caller_kernel_job_membership_verified'] is True and before['coordinator_lock_observed_held'] is True,
        'conduction_actual_group_admission_required')
    native['declared']=declared;native['group_id']=before['group_id']
    return native

def verify_group(c,path,root,*,case_id=None):
    pointer=h.verified_pointer(c.data,path,c.seal,False);folder=h.member(c.data,pointer['attempt_relative'])
    value=h.read(folder/'result.json');rows=value['cases']
    h.need(value.get('kind')==GROUP_KIND and value.get('root_commit')==root and value.get('native_group_complete') is True and
        value.get('all_owned_worker_jobs_closed') is True and value.get('finished') is True and
        value['producer_sha256']==h.sha((c.source/(h.SCRIPTS+'run_conduction_native_group.py')).read_bytes()),
        'conduction_closed_group_required')
    admission.batch_valid(c.recipe,list(rows))
    capture=h.read(folder/'group-capture.json');registry=private(capture['directory'])
    h.need(registry.is_relative_to(c.data/'GroupWorkers'),'conduction_group_registry_scope')
    files={str(private(p)):p for p in registry.rglob('*') if p.is_file()}
    from .windows_group_reservation import record as full_record
    h.need(set(files)=={r['path'] for r in capture['files']} and
        all(full_record(files[r['path']])==r for r in capture['files']),'conduction_group_registry_changed')
    manifest=h.read(registry/'groups'/value['group_id']/'manifest.json')
    state=h.read(registry/'groups'/value['group_id']/'state.json');run=h.read(folder/'group-run.json')
    h.need({w['case_id'] for w in manifest['workers']}==set(rows) and
        state['state']=='closed' and state['closure']['mode']=='owned_jobs_closed' and
        len(state['closure']['jobs'])==len(rows) and all(j['pids']==[] for j in state['closure']['jobs']) and
        run['all_owned_worker_jobs_closed'] is True,'conduction_actual_outer_closure_required')
    if case_id is not None:
        h.need(case_id in rows and rows[case_id].get('native_checks_passed') is True,'conduction_group_member_not_accepted')
        row=rows[case_id];ref=row['native_pointer'];p=private(ref['path'])
        h.need(full_record(p)==ref,'conduction_group_member_pointer_changed')
        native=verified_native(c,p,root)
        h.need(native['group_id']==value['group_id'] and native['pointer']['manifest']['sha256']==row['native_manifest_sha256'],
            'conduction_group_member_scope_changed')
    return value

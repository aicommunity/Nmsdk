"""Explicit per-unit CPU/priority constraints, checked before native exec."""
import copy
import os
from pathlib import Path
from .native_evidence import require
from .runtime import digest_json


def validate(value):
    require(type(value) is dict and set(value) in ({'cpu_affinity','nice'},{'cpu_affinity','nice','require_cpu_quota'}),'contained_scheduling_schema')
    if 'require_cpu_quota' in value:require(type(value['require_cpu_quota']) is bool,'contained_scheduling_quota_policy')
    cpus=value['cpu_affinity']
    require(type(cpus) is list and 1<=len(cpus)<=256 and all(type(v) is int and 0<=v<=65535 for v in cpus)
            and cpus==sorted(set(cpus)),'contained_scheduling_cpus')
    require(type(value['nice']) is int and 0<=value['nice']<=19,'contained_scheduling_nice')
    return copy.deepcopy(value)


def properties(value):
    value=validate(value)
    result=['--property=CPUAffinity='+' '.join(map(str,value['cpu_affinity'])),
            '--property=Nice='+str(value['nice'])]
    if value.get('require_cpu_quota',True):result.append('--property=CPUQuota='+str(100*len(value['cpu_affinity']))+'%')
    return result


def check_quota(value,quota,reason):
    """A missing controller is permitted only by an explicit affinity-only policy."""
    value=validate(value)
    if quota is None:
        require(value.get('require_cpu_quota') is False,reason)
        return
    require(type(quota) is str,reason)
    parts=quota.split()
    require(len(parts)==2 and parts[1].isdigit() and int(parts[1])>0 and
            (parts[0]=='max' or (parts[0].isdigit() and int(parts[0])>0)),reason)
    if value.get('require_cpu_quota',True):
        require(parts[0]!='max' and int(parts[0])==len(value['cpu_affinity'])*int(parts[1]),reason)


def capture(value,binding,group):
    """The launcher is still waiting for start.ack; model code cannot run."""
    value=validate(value);pid=binding['initial_main_pid'];start=binding['initial_start_ticks']
    require((Path('/proc')/str(pid)/'stat').read_text().rsplit(') ',1)[1].split()[19]==start,
            'contained_scheduling_process_changed')
    quota_path=group/'cpu.max'
    quota=quota_path.read_text().strip() if quota_path.exists() else None
    check_quota(value,quota,'contained_scheduling_cpu_quota_not_applied')
    members=sorted(map(int,(group/'cgroup.procs').read_text().split()));require(members==[pid],'contained_scheduling_pre_exec_members')
    threads=[]
    for path in sorted((Path('/proc')/str(pid)/'task').iterdir()):
        tid=int(path.name);stat=(path/'stat').read_text().rsplit(') ',1)[1].split()
        affinity=sorted(os.sched_getaffinity(tid));nice=os.getpriority(os.PRIO_PROCESS,tid)
        require(affinity==value['cpu_affinity'] and nice==value['nice'],'contained_scheduling_not_applied')
        threads.append(dict(tid=tid,start_ticks=stat[19],cpu_affinity=affinity,nice=nice))
    require(threads and (Path('/proc')/str(pid)/'stat').read_text().rsplit(') ',1)[1].split()[19]==start,
            'contained_scheduling_process_changed')
    body=dict(kind='timelearner_contained_scheduling_readback',schema_version=1,binding_sha256=binding['sha256'],
        scheduling=value,cpu_max=quota,initial_members=members,initial_threads=threads,before_native_exec=True,scientific_verdict=None)
    return dict(body,sha256=digest_json(body))


def audit(proof,value,binding):
    value=validate(value)
    require(type(proof) is dict and set(proof)=={'kind','schema_version','binding_sha256','scheduling','cpu_max',
            'initial_members','initial_threads','before_native_exec','scientific_verdict','sha256'} and
        proof['sha256']==digest_json({k:v for k,v in proof.items() if k!='sha256'}) and
        proof['kind']=='timelearner_contained_scheduling_readback' and type(proof['schema_version']) is int and
        proof['schema_version']==1 and proof['binding_sha256']==binding['sha256'] and proof['scheduling']==value and
        proof['before_native_exec'] is True and proof['scientific_verdict'] is None,'contained_scheduling_readback_changed')
    validate(proof['scheduling'])
    check_quota(value,proof['cpu_max'],'contained_scheduling_quota_changed')
    pid=binding['initial_main_pid']
    require(proof['initial_members']==[pid] and type(proof['initial_threads']) is list and proof['initial_threads'],
            'contained_scheduling_members_changed')
    ids=set()
    for thread in proof['initial_threads']:
        require(type(thread) is dict and set(thread)=={'tid','start_ticks','cpu_affinity','nice'} and
            type(thread['tid']) is int and thread['tid']>0 and thread['tid'] not in ids and
            type(thread['start_ticks']) is str and thread['start_ticks'].isdigit() and
            type(thread['cpu_affinity']) is list and all(type(v) is int for v in thread['cpu_affinity']) and
            type(thread['nice']) is int and thread['cpu_affinity']==value['cpu_affinity'] and thread['nice']==value['nice'],
            'contained_scheduling_thread_changed')
        ids.add(thread['tid'])
    require(any(t['tid']==pid and t['start_ticks']==binding['initial_start_ticks'] for t in proof['initial_threads']),
            'contained_scheduling_identity_changed')

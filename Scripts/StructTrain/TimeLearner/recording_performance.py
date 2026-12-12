"""Read native performance counters during the existing post-job capture hold.

No sampling thread, calculation, acknowledgement or process policy is added.
Missing metrics invalidate a performance claim, not an already completed physical
observation. Kernel IO counters are not measurements of SMB network traffic.
"""
import os
from pathlib import Path
import sys
from .native_evidence import load,require
from .generated_metadata import write_json_record
from .runtime import digest_json


def _parse_linux_metrics(stat,status,io,*,pid,start_ticks,ticks_per_second):
    head,tail=stat.rsplit(') ',1);fields=tail.split()
    require(head.split(' (',1)[0]==str(pid) and len(fields)>=22 and fields[19]==start_ticks,
            'performance_process_identity_changed')
    require(type(ticks_per_second) is int and ticks_per_second>0,'performance_clock_ticks')
    user,system=int(fields[11]),int(fields[12]);require(user>=0 and system>=0,'performance_cpu_ticks')
    memory={}
    for line in status.splitlines():
        key,_,value=line.partition(':')
        if key in ('VmHWM','VmRSS'):
            parts=value.split();require(len(parts)==2 and parts[1]=='kB' and parts[0].isdigit(),
                                        'performance_memory_counter')
            require(key not in memory,'performance_duplicate_memory_counter');memory[key]=int(parts[0])*1024
    require(set(memory)=={'VmHWM','VmRSS'} and memory['VmHWM']>=memory['VmRSS'],'performance_memory_counter')
    counters={}
    for line in io.splitlines():
        key,separator,value=line.partition(':');require(separator and key not in counters,'performance_io_counter')
        counters[key]=int(value)
    required={'rchar','wchar','syscr','syscw','read_bytes','write_bytes'}
    require(required<=set(counters) and all(counters[k]>=0 for k in required),'performance_io_counter')
    return dict(cpu_user_seconds=user/ticks_per_second,cpu_system_seconds=system/ticks_per_second,
        cpu_user_ticks=user,cpu_system_ticks=system,clock_ticks_per_second=ticks_per_second,
        peak_rss_bytes=memory['VmHWM'],rss_at_capture_bytes=memory['VmRSS'],io=counters)


def _bounded(path):
    with path.open('rb') as stream:raw=stream.read(65537)
    require(len(raw)<=65536,'performance_proc_file_budget')
    return raw.decode('utf-8')


class NativePerformanceCapture:
    """Pass this callable as run_job(..., monitor=capture) in an A/B driver."""
    def __init__(self,process_directory,executable):
        self.directory=Path(process_directory);self.executable=Path(executable).resolve(strict=True)
        self.result=None;self.error=None

    def __call__(self,state):
        if state is None or self.result is not None or self.error is not None or state['all_processes_closed']:
            return
        ready_path=self.directory/'capture-ready.json'
        if not ready_path.is_file() or (self.directory/'capture-ack.json').exists():return
        try:
            require(sys.platform=='linux','performance_linux_capture_required')
            binding=state['binding'];ready=load(ready_path)
            pid=binding['initial_main_pid'];start=binding['initial_start_ticks']
            require(ready==dict(kind='native_runtime_capture_ready',schema_version=1,pid=pid,start_ticks=start),
                    'performance_capture_identity')
            proc=Path('/proc')/str(pid)
            require((proc/'exe').resolve(strict=True)==self.executable,'performance_executable_changed')
            epoch=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
            request=load(self.directory/'contained/request.json')
            require(request['boot_id']==epoch and request['unit']==binding['unit'] and request['uid']==os.getuid() and
                    request['sha256']==binding['request_sha256']==digest_json({k:v for k,v in request.items() if k!='sha256'}),
                    'performance_process_epoch')
            metrics=_parse_linux_metrics(_bounded(proc/'stat'),_bounded(proc/'status'),_bounded(proc/'io'),
                pid=pid,start_ticks=start,ticks_per_second=os.sysconf('SC_CLK_TCK'))
            scheduling=None
            if request.get('schema_version')==2:
                from .contained_scheduling import validate,check_quota
                from .contained_process import _group_path
                expected=validate(request['scheduling']);threads=[]
                for path in sorted((proc/'task').iterdir()):
                    tid=int(path.name);stat=_bounded(path/'stat').rsplit(') ',1)[1].split()
                    affinity=sorted(os.sched_getaffinity(tid));nice=os.getpriority(os.PRIO_PROCESS,tid)
                    require(affinity==expected['cpu_affinity'] and nice==expected['nice'],'performance_native_scheduling_changed')
                    threads.append(dict(tid=tid,start_ticks=stat[19],cpu_affinity=affinity,nice=nice))
                quota_path=_group_path(binding['control_group'])/'cpu.max'
                quota=quota_path.read_text().strip() if quota_path.exists() else None
                require(bool(threads),'performance_native_threads_missing')
                check_quota(expected,quota,'performance_native_cpu_quota_changed')
                scheduling=dict(requested=expected,cpu_max=quota,threads=threads)
            after=_bounded(proc/'stat').rsplit(') ',1)[1].split()
            require(after[19]==start and (proc/'exe').resolve(strict=True)==self.executable and
                    not (self.directory/'capture-ack.json').exists(),'performance_process_identity_changed')
            self.result=dict(kind='nmsdk_native_performance_capture',schema_version=1,
                phase='native_work_closed_before_runtime_capture_ack',binding=binding,boot_id=epoch,
                executable=str(self.executable),runtime_fingerprint=request['runtime_fingerprint'],
                metrics=metrics,includes_native_import_export=True,late_process_teardown_not_measured=True,
                scheduling_at_capture=scheduling,
                scope='native main process and its threads; excludes Python controller',
                kernel_io_is_network_traffic_measurement=False,scientific_verdict=None)
            write_json_record(self.directory/'native-performance.json',self.result,output_root=self.directory)
        except Exception as error:
            self.result=None;self.error=str(error)
            # Performance instrumentation cannot rewrite a physical result or
            # replace the supervisor's existing ownership/capture checks.

    def require_complete(self):
        require(self.result is not None and self.error is None,'performance_metrics_incomplete:'+str(self.error))
        return self.result

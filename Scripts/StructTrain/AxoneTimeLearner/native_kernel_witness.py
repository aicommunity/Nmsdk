"""Query/synchronize-only Windows process observation, never process ownership."""
import ctypes
from datetime import datetime,timezone
from pathlib import PureWindowsPath

from Scripts.StructTrain.TimeLearner.windows_process import _Windows

READ_ONLY_PROCESS_ACCESS=0x1000|0x100000


def need(value,reason):
    if not value:raise ValueError('native_kernel_witness_'+reason)


def path(value):
    need(type(value) is str and bool(value),'executable_string')
    p=PureWindowsPath(value)
    need(p.is_absolute() and '..' not in p.parts,'absolute_executable')
    return str(p).casefold()


def creation(value):
    need(type(value) is str and value.isdecimal() and int(value)>0,'creation_filetime')
    return value


class ReadOnlyProcess:
    """The handle has QUERY_LIMITED_INFORMATION|SYNCHRONIZE, no terminate right."""
    def __init__(self,pid,*,api=None,opener=None):
        need(type(pid) is int and 0<pid<2**32,'pid')
        self.api=api if api is not None else _Windows()
        if opener is None:
            kernel=ctypes.WinDLL('kernel32',use_last_error=True)
            opener=kernel.OpenProcess
            opener.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong]
            opener.restype=ctypes.c_void_p
        self.pid=pid;self.handle=opener(READ_ONLY_PROCESS_ACCESS,False,pid)
        if not self.handle:raise ctypes.WinError(ctypes.get_last_error())
        self.initial=None

    def __enter__(self):return self

    def __exit__(self,*_):
        if self.handle is not None:
            self.api.close(self.handle);self.handle=None

    def sample(self):
        need(self.handle is not None,'closed_handle')
        need(self.api.running(self.handle),'process_not_live_before_sample')
        row=self.api.identity(self.handle)
        creation(row['creation_filetime']);path(row['executable'])
        need(self.api.running(self.handle),'process_not_live_after_sample')
        if self.initial is not None:need(row==self.initial,'retained_handle_identity_changed')
        else:self.initial=dict(row)
        return dict(pid=self.pid,**row,observed_from_live_kernel_handle=True,
                    requested_access=READ_ONLY_PROCESS_ACCESS,process_owned_by_observer=False)

    def wait(self,milliseconds):
        need(self.handle is not None and type(milliseconds) is int and 0<=milliseconds<=30000,'wait_arguments')
        result=self.api.wait(self.handle,milliseconds)
        need(result in (0,258),'kernel_wait_failed')
        return result==0


def match_observation(observed,declared,runtime):
    need(type(observed['pid']) is int and observed['pid']==declared['pid'],'native_pid')
    need(creation(observed['creation_filetime'])==creation(declared['creation_filetime']),'native_creation')
    need(path(observed['executable'])==path(declared['executable'])==path(runtime['executable']['path']),
         'native_executable')
    need(observed['observed_from_live_kernel_handle'] is True and
         observed['requested_access']==READ_ONLY_PROCESS_ACCESS and
         observed['process_owned_by_observer'] is False,'read_only_live_observation')
    need(declared['runtime_fingerprint']==runtime['runtime_fingerprint'] and
         declared['suspended_until_limits_applied'] is True and type(declared['job_name']) is str and
         declared['job_name'].startswith('Local\\TimeLearner-'),'declared_native_context')


def witness(observed,declared,runtime,*,attempt_id,identity_record,observer_record):
    match_observation(observed,declared,runtime)
    need(type(attempt_id) is str and bool(attempt_id),'attempt')
    return dict(kind='axone_independent_native_kernel_witness',schema_version=1,
        attempt_id=attempt_id,pid=observed['pid'],creation_filetime=observed['creation_filetime'],
        executable=observed['executable'],runtime_fingerprint=runtime['runtime_fingerprint'],
        observed_from_live_kernel_handle=True,observed_utc=datetime.now(timezone.utc).isoformat(),
        requested_access=READ_ONLY_PROCESS_ACCESS,process_owned_by_observer=False,
        native_job_membership_independently_queried=False,declared_job_name=declared['job_name'],
        native_identity_record=identity_record,observer_source_record=observer_record,
        models_executed_by_observer=False,native_repeated=False,full_P8_accepted=False)

"""Temporary, nonpersistent alias of the same share for legacy E: input paths."""
from __future__ import annotations
from contextlib import contextmanager
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path

REMOTE=r'\\10.245.1.15\E'


@contextmanager
def archive_drive(data,verify):
    kernel=C.WinDLL('kernel32',use_last_error=True);mpr=C.WinDLL('mpr',use_last_error=True)
    class Resource(C.Structure):
        _fields_=[('scope',W.DWORD),('type',W.DWORD),('display',W.DWORD),('usage',W.DWORD),
            ('local',W.LPWSTR),('remote',W.LPWSTR),('comment',W.LPWSTR),('provider',W.LPWSTR)]
    drives=kernel.GetLogicalDrives;drives.argtypes=[];drives.restype=W.DWORD
    add=mpr.WNetAddConnection2W;add.argtypes=[C.POINTER(Resource),W.LPCWSTR,W.LPCWSTR,W.DWORD];add.restype=W.DWORD
    cancel=mpr.WNetCancelConnection2W;cancel.argtypes=[W.LPCWSTR,W.DWORD,W.BOOL];cancel.restype=W.DWORD
    get=mpr.WNetGetConnectionW;get.argtypes=[W.LPCWSTR,W.LPWSTR,C.POINTER(W.DWORD)];get.restype=W.DWORD
    mask=drives()
    if not mask:raise C.WinError(C.get_last_error())
    created=False;record=dict(local_drive='E:',remote=REMOTE,persistent=False,created_by_this_control=False,released=None)
    if not mask&(1<<4):
        resource=Resource();resource.type=1;resource.local='E:';resource.remote=REMOTE
        error=add(C.byref(resource),None,None,0)
        if error:raise C.WinError(error)
        created=True;record['created_by_this_control']=True
    try:
        actual=Path(r'E:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True)
        verify(actual)
        if actual!=data:raise RuntimeError('node_control_E_alias_not_same_archive')
        yield record
    finally:
        if created:
            value=C.create_unicode_buffer(32768);length=W.DWORD(len(value));error=get('E:',value,C.byref(length))
            if not error and value.value.casefold()==REMOTE.casefold():
                result=cancel('E:',0,False);record.update(released=result==0,release_error_code=int(result))
            else:record.update(released=False,release_error_code=int(error),release_refused_changed_mapping=True)
        else:record.update(released=True,preexisting_mapping_preserved=True)

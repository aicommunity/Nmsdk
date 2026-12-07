"""Read E/Y mappings in the real interactive .14 user; change no connection."""
import ast
import ctypes
from ctypes import wintypes as W
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback

assert socket.gethostname().upper()=='RYZEN7-5825U'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
OWN=C/'retained-g09-query337-source-01'
OWNER=C/'retained-g09-query337-owner-01'
OUT=C/'retained-g09-query337-01'
OLD=Path(r'C:\Projects\nmsdk-axone-staging\peer-main-b80d969b-g09-n14-01\result.json')
GIT=Path(r'C:\Program Files\Git\cmd\git.exe')
sys.path.insert(0,str(SDK))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=65536
    with Path(path).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())


def source():
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    assert own['kind']=='axone_retained_g09_readonly_alias_query_source'
    assert own['policy']==dict(query_only=True,release_connection=False,force=False,models_executed=False,
        letters=['E:','Y:'],memory_bytes=512*1024**2,maximum_processes=4,maximum_wall_seconds=120)
    blob=subprocess.check_output([str(GIT),'hash-object','--no-filters',str(Path(__file__))],creationflags=0x08000000).decode().strip()
    assert blob==own['entry_git_blob']
    ast.parse(Path(__file__).read_bytes())
    return own


def mapping(letter):
    dll=ctypes.WinDLL('mpr',use_last_error=True);call=dll.WNetGetConnectionW
    call.argtypes=[W.LPCWSTR,W.LPWSTR,ctypes.POINTER(W.DWORD)];call.restype=W.DWORD
    size=W.DWORD(32768);buffer=ctypes.create_unicode_buffer(size.value)
    error=int(call(letter,buffer,ctypes.byref(size)))
    assert error in (0,2250),('query_mapping_error',letter,error)
    return dict(local_drive=letter,error=error,remote=buffer.value if error==0 else None)


def worker():
    own=source();OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_retained_g09_interactive_alias_query',finished=False,complete=False,models_executed=False,
        Native_repeated=False,Train_repeated=False,mapping_modified=False,smb_handles_closed=False,
        connection_release_called=False,forced_disconnect=False)
    try:
        expected=dict(bytes=14685,sha256='c560c7a94fc13b667a9a6b7e9dcd7bb1616c340a66236ab1017221bdbd4b5c9d')
        assert record(OLD)==expected
        old=read(OLD);assert old['archive_drive']['created_by_this_control'] and old['archive_drive']['release_error_code']==2401
        assert old['archive_drive']['remote'].casefold()==r'\\10.245.1.15\E'.casefold()
        kernel=ctypes.WinDLL('kernel32',use_last_error=True);call=kernel.ProcessIdToSessionId
        call.argtypes=[W.DWORD,ctypes.POINTER(W.DWORD)];call.restype=W.BOOL
        session=W.DWORD();assert call(os.getpid(),ctypes.byref(session))
        before=[mapping(v) for v in ('E:','Y:')];after=[mapping(v) for v in ('E:','Y:')]
        assert before==after and record(OLD)==expected
        state.update(complete=True,producer_root=own['root_commit'],entry_git_blob=own['entry_git_blob'],
            checked_utc_unix_ns=time.time_ns(),interactive_session_id=int(session.value),
            before=before,after=after,original_creator_receipt=dict(path=str(OLD),**expected),
            own_E_mapping_absent=before[0]['error']==2250,
            own_E_still_points_to_original_archive=before[0]['error']==0 and before[0]['remote'].casefold()==old['archive_drive']['remote'].casefold())
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];source();OWNER.mkdir(exist_ok=False)
    state=dict(kind='axone_retained_g09_readonly_alias_query_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'retained-g09-query337-job-01',
            memory_bytes=512*1024**2,maximum_processes=4,maximum_wall_seconds=120) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']
        assert read(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())

"""Read current fleet load through the jump host; never start or stop jobs.

Native processes, live recorded controllers and unrelated host load are separate
observations. An idle-looking host is not proof of an admitted SDK or a free
reservation. Assignment still uses the real worker lock and resource registry.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime
import json
from pathlib import Path
import subprocess
import time


WORKERS = (
    ('Elder', '10.245.1.11', 'linux', 'python3', '/home/user/timelearner-refactor', 16),
    ('M40', '10.245.1.17', 'linux', 'python3', '/media/user/Data/TimeLearnerRefactor', 16),
    ('Win14', '10.245.1.14', 'windows', 'C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe', 'C:/Projects/TimeLearnerWorker', 32),
    ('Win8', '10.245.1.8', 'windows', 'C:/Python313/python.exe', 'D:/Projects/TimeLearnerWorker', 32),
    ('Jump12', '10.245.1.12', 'linux', 'python3', '/home/user/Nmsdk', 32),
    ('Worker4', '10.245.1.4', 'linux', 'python3', '/home/user/Nmsdk-experiments', 16),
)

# User allocation04.12.2026: Windows8/14 belong to another study. Keep their
# read-only inventory endpoints for retained data, but never default them into
# the compute fleet or its scheduling priority.
COMPUTE_WORKER_NAMES = ('Elder', 'M40', 'Jump12', 'Worker4')
ARCHIVE_ONLY_WORKER_NAMES = ('Win14', 'Win8')

# This standard-library probe writes neither the SDK nor remote metadata.
PROBE = r'''
from pathlib import Path
import ctypes,datetime,json,os,shutil,subprocess,time
base=Path(BASE);kind=PLATFORM
def role(name):
 name=name.lower()
 if name.startswith(('neuromodelercon','test_pulselib_')):return 'native'
 if name in ('cmake','cmake.exe','ninja','ninja.exe','cl','cl.exe','cc1plus','c++','g++'):return 'build'
 return None
def linux_processes():
 result={}
 for p in Path('/proc').glob('[0-9]*'):
  try:
   text=(p/'stat').read_text();fields=text.rsplit(') ',1)[1].split()
   name=text.split('(',1)[1].rsplit(')',1)[0]
   try:exe=str((p/'exe').resolve(strict=True));name=Path(exe).name
   except (OSError,RuntimeError):exe=None
   category=role(name)
   if category:result[int(p.name)]=dict(pid=int(p.name),name=name,executable=exe,role=category,start_identity=fields[19],cpu_seconds=(int(fields[11])+int(fields[12]))/os.sysconf('SC_CLK_TCK'),resident_bytes=int(fields[21])*os.sysconf('SC_PAGE_SIZE'))
  except (OSError,ValueError,IndexError):pass
 return result
if kind=='linux':
 def cpu():return list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:9]))
 mem={k:int(v.split()[0])*1024 for k,v in [l.split(':',1)for l in Path('/proc/meminfo').read_text().splitlines()]}
 memory=dict(total_bytes=mem['MemTotal'],available_bytes=mem['MemAvailable'])
 sample0=cpu();process0=linux_processes();started=time.monotonic();time.sleep(1);sample1=cpu();elapsed=time.monotonic()-started;process1=linux_processes()
 delta=[b-a for a,b in zip(sample0,sample1)];total=sum(delta);busy=total-delta[3]-delta[4];percent=100*busy/total if total>0 else None
 load=list(os.getloadavg());boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
 def owner_live(record):
  try:
   if record.get('boot_id')!=boot:return False
   fields=(Path('/proc')/str(record['pid'])/'stat').read_text().rsplit(') ',1)[1].split()
   return fields[0]not in ('Z','X')and fields[19]==str(record['start_ticks'])
  except (OSError,KeyError,IndexError):return False
else:
 from ctypes import wintypes as W
 k=ctypes.WinDLL('kernel32',use_last_error=True)
 class Memory(ctypes.Structure):
  _fields_=[('length',W.DWORD),('load',W.DWORD),('total',ctypes.c_ulonglong),('available',ctypes.c_ulonglong),('total_page',ctypes.c_ulonglong),('available_page',ctypes.c_ulonglong),('total_virtual',ctypes.c_ulonglong),('available_virtual',ctypes.c_ulonglong),('extended',ctypes.c_ulonglong)]
 m=Memory();m.length=ctypes.sizeof(m)
 if not k.GlobalMemoryStatusEx(ctypes.byref(m)):raise ctypes.WinError(ctypes.get_last_error())
 memory=dict(total_bytes=m.total,available_bytes=m.available)
 def cpu():
  values=[W.FILETIME()for _ in range(3)]
  if not k.GetSystemTimes(*[ctypes.byref(v)for v in values]):raise ctypes.WinError(ctypes.get_last_error())
  return [(v.dwHighDateTime<<32)|v.dwLowDateTime for v in values]
 def windows_processes():
  ps="$names=@('cmake','ninja','cl');$rows=@(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like 'NeuroModelerCon*' -or $_.ProcessName -like 'Test_PulseLib_*' -or $_.ProcessName -in $names } | ForEach-Object { [pscustomobject]@{pid=$_.Id;name=$_.ProcessName;executable=$_.Path;start_identity=[string]$_.StartTime.ToUniversalTime().ToFileTimeUtc();cpu_seconds=[double]$_.CPU;resident_bytes=$_.WorkingSet64} });ConvertTo-Json -InputObject $rows -Compress"
  p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,text=True,timeout=15,creationflags=0x08000000)
  if p.returncode:raise RuntimeError('process_inventory_failed')
  values=json.loads(p.stdout or '[]');values=[values]if type(values)is dict else values
  return {r['pid']:dict(r,role=role(r['name']))for r in values}
 sample0=cpu();process0=windows_processes();started=time.monotonic();time.sleep(1);process1=windows_processes();sample1=cpu();elapsed=time.monotonic()-started
 delta=[b-a for a,b in zip(sample0,sample1)];total=delta[1]+delta[2];percent=100*(total-delta[0])/total if total>0 else None;load=None
 k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE
 k.CloseHandle.argtypes=[W.HANDLE];k.CloseHandle.restype=W.BOOL
 k.GetProcessTimes.argtypes=[W.HANDLE,*([ctypes.POINTER(W.FILETIME)]*4)];k.GetProcessTimes.restype=W.BOOL
 k.GetExitCodeProcess.argtypes=[W.HANDLE,ctypes.POINTER(W.DWORD)];k.GetExitCodeProcess.restype=W.BOOL
 k.QueryFullProcessImageNameW.argtypes=[W.HANDLE,W.DWORD,W.LPWSTR,ctypes.POINTER(W.DWORD)];k.QueryFullProcessImageNameW.restype=W.BOOL
 def owner_live(record):
  if not all(n in record for n in ('pid','creation_filetime','executable')):return False
  handle=k.OpenProcess(0x1000,False,record['pid'])
  if not handle:return False
  try:
   status=W.DWORD()
   if not k.GetExitCodeProcess(handle,ctypes.byref(status))or status.value!=259:return False
   values=[W.FILETIME()for _ in range(4)]
   if not k.GetProcessTimes(handle,*[ctypes.byref(v)for v in values])or str((values[0].dwHighDateTime<<32)|values[0].dwLowDateTime)!=str(record['creation_filetime']):return False
   buffer=ctypes.create_unicode_buffer(32768);length=W.DWORD(len(buffer))
   return bool(k.QueryFullProcessImageNameW(handle,0,buffer,ctypes.byref(length)))and os.path.normcase(buffer.value)==os.path.normcase(record['executable'])
  finally:k.CloseHandle(handle)
processes=[]
for pid,record in process1.items():
 old=process0.get(pid)
 record['single_core_percent']=100*(record['cpu_seconds']-old['cpu_seconds'])/elapsed if old and old['start_identity']==record['start_identity']else None
 processes.append(record)
active=[];owner_errors=0
roots=[base/'readbacks',base/'jobs',base/'controls']
if kind=='linux'and base==Path('/home/user/Nmsdk'):
 roots.extend([Path('/home/user')/name/role for name in ('Nmsdk-experiments','Nmsdk-operators')for role in ('readbacks','jobs')])
for root in roots:
 if not root.is_dir():continue
 for d in root.iterdir():
  p=d/'owner.json'
  if not p.is_file():continue
  try:
   record=json.loads(p.read_bytes())
   if owner_live(record):
    progress=d/'progress.json';stage=json.loads(progress.read_bytes())if progress.is_file()else None
    active.append(dict(directory=str(d),pid=record['pid'],progress=stage))
  except (OSError,ValueError,TypeError):owner_errors+=1
disk=shutil.disk_usage(base)
print(json.dumps(dict(schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),cpu=dict(logical_cpus=os.cpu_count(),busy_percent=percent,used_logical_cores=(os.cpu_count()*percent/100 if percent is not None else None),sample_seconds=elapsed,load_average=load),memory=memory,disk=dict(path=str(base),free_bytes=disk.free,total_bytes=disk.total),recognized_processes=processes,live_recorded_controllers=active,unreadable_owner_records=owner_errors,process_inventory_is_not_a_reservation_or_SDK_admission=True),allow_nan=False))
'''


def collect(worker, *, jump='user@10.245.1.12', timeout=45):
    name, address, platform, python, base, floor = worker
    probe = PROBE.replace('BASE', repr(base)).replace('PLATFORM', repr(platform))
    command = ['ssh', '-T', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8']
    if address != '10.245.1.12':
        command += ['-J', jump]
    command += ['user@'+address, python+' -B -']
    started = time.monotonic()
    try:
        result = subprocess.run(command, input=probe, text=True, encoding='utf-8',
                                capture_output=True, timeout=timeout)
        if result.returncode:
            return dict(name=name, address=address, access='failed',
                        returncode=result.returncode, diagnostic=result.stderr[-2000:])
        value = json.loads(result.stdout)
        if value.get('schema_version') != 1 or type(value['recognized_processes']) is not list:
            raise ValueError('unknown_fleet_probe_schema')
        cpu = value['cpu']['busy_percent']
        if cpu is not None and not 0 <= cpu <= 100:
            raise ValueError('invalid_fleet_cpu_sample')
        if not 0 <= value['memory']['available_bytes'] <= value['memory']['total_bytes']:
            raise ValueError('invalid_fleet_memory_sample')
        native = [p for p in value['recognized_processes'] if p['role'] == 'native']
        builds = [p for p in value['recognized_processes'] if p['role'] == 'build']
        activity = ('native_computation' if native else 'build' if builds else
                    'live_controller_or_analysis' if value['live_recorded_controllers'] else
                    'other_host_work' if (value['cpu']['busy_percent'] or 0) >= 20 else
                    'no_recognized_task')
        return dict(name=name, address=address, access='ok', activity=activity,
                    minimum_free_bytes=floor*1024**3,
                    disk_floor_satisfied=value['disk']['free_bytes'] >= floor*1024**3,
                    native_processes=len(native), build_processes=len(builds),
                    observation=value, query_wall_seconds=time.monotonic()-started)
    except (subprocess.TimeoutExpired, ValueError, KeyError, OSError) as error:
        return dict(name=name, address=address, access='unavailable', diagnostic=str(error))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', nargs='+', choices=[w[0] for w in WORKERS])
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(argv)
    selected_names = COMPUTE_WORKER_NAMES if args.workers is None else args.workers
    selected = [w for w in WORKERS if w[0] in selected_names]
    with ThreadPoolExecutor(max_workers=len(selected)) as executor:
        rows = list(executor.map(collect, selected))
    report = dict(kind='timelearner_fleet_load', schema_version=1,
                  UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  workers=rows, priority_order=list(COMPUTE_WORKER_NAMES),
                  archive_only_workers=list(ARCHIVE_ONLY_WORKER_NAMES),
                  starts_or_stops_jobs=False, scientific_verdict=None)
    if args.output:
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2,
                                          allow_nan=False)+'\n', encoding='utf-8')
    for row in rows:
        if row['access'] != 'ok':
            print(row['name']+': '+row['access']+'; '+row['diagnostic'])
            continue
        value = row['observation']; cpu = value['cpu']['busy_percent']
        print(f"{row['name']}: {row['activity']}; CPU={cpu:.1f}%" if cpu is not None else
              row['name']+': '+row['activity']+'; CPU=unknown', end='; ')
        print(f"RAM free={value['memory']['available_bytes']/1024**3:.1f} GiB; "
              f"disk free={value['disk']['free_bytes']/1024**3:.1f} GiB; "
              f"native={row['native_processes']}; build={row['build_processes']}")
    return 0 if all(row['access'] == 'ok' for row in rows) else 2


if __name__ == '__main__':
    raise SystemExit(main())

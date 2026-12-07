from pathlib import Path
import json, sys, subprocess, ctypes
from ctypes import wintypes
base=Path('C:/Projects/TimeLearnerWorker')
class Memory(ctypes.Structure):
    _fields_=[('length',wintypes.DWORD),('load',wintypes.DWORD),('total',ctypes.c_ulonglong),('available',ctypes.c_ulonglong),('page_total',ctypes.c_ulonglong),('page_available',ctypes.c_ulonglong),('virtual_total',ctypes.c_ulonglong),('virtual_available',ctypes.c_ulonglong),('extended',ctypes.c_ulonglong)]
memory=Memory();memory.length=ctypes.sizeof(memory)
assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
command="$ErrorActionPreference='Stop';$tlScheduler=New-Object -ComObject Schedule.Service;$tlScheduler.Connect();$tlActive=@($tlScheduler.GetFolder('\\').GetTasks(0)|Where-Object {$_.Name -like 'TimeLearner-*' -and $_.GetInstances(0).Count -gt 0}|ForEach-Object {$_.Name});ConvertTo-Json -InputObject $tlActive -Compress"
p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
assert p.returncode==0
old=base/'git-transfers/frozen-physical-model-evaluation-win-a2/git-delivery.json'
spec=base/'controls/frozen-physical-model-evaluation-win-a2/build-specification.json'
print(json.dumps(dict(operator_file=globals().get('__file__'),argv=sys.argv,active_tasks=json.loads(p.stdout.decode('utf-8-sig')),available_memory=memory.available,total_memory=memory.total,prior_git_delivery=old.is_file(),prior_build_specification=spec.is_file(),new_source_exists=(base/'source-terminal-physical-data8-win-a1').exists(),prior_specification=json.loads(spec.read_bytes()) if spec.is_file() else None)))

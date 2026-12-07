from pathlib import Path
import datetime,json,subprocess
b=Path('C:/Projects/TimeLearnerWorker');cmd="$o=Get-CimInstance Win32_OperatingSystem;[pscustomobject]@{TotalVisibleMemoryKiB=$o.TotalVisibleMemorySize;FreePhysicalMemoryKiB=$o.FreePhysicalMemory;TotalVirtualMemoryKiB=$o.TotalVirtualMemorySize;FreeVirtualMemoryKiB=$o.FreeVirtualMemory}|ConvertTo-Json -Compress"
p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',cmd],capture_output=True,timeout=20,creationflags=subprocess.CREATE_NO_WINDOW);assert p.returncode==0;r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),memory=json.loads(p.stdout.decode('utf-8-sig')),source_request_files={})
for leaf in ('jobs/windows-two-sweep-recognition-at29-baseline/process/request.json','jobs/windows-two-sweep-recognition-at29-baseline/process/limits.json'):
 p=b/leaf
 if p.is_file()and p.stat().st_size<32000:r['source_request_files'][leaf]=json.loads(p.read_bytes())
print(json.dumps(r,allow_nan=False))

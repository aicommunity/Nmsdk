from pathlib import Path
import json,sys,time
p=Path(sys.argv[1]);end=time.monotonic()+30
while time.monotonic()<end:
 if (p/'observer-refusal.json').exists():raise SystemExit(17)
 if (p/'observer-ready.json').is_file():
  a=json.loads((p/'observer-ready.json').read_text(encoding='utf-8'));r=json.loads((p/'compiler-process/request.json').read_text(encoding='utf-8'));o=json.loads((p/'compiler-process/owned-process.json').read_text(encoding='utf-8'));assert a['kind']=='windows_compiler_observer_ready' and a['job_name']==r['job_name']==o['job_name'] and a['runtime_fingerprint']==r['runtime']['runtime_fingerprint'] and a['main_pid']==o['pid'] and a['main_creation_filetime']==o['creation_filetime'];raise SystemExit(0)
 time.sleep(.01)
raise SystemExit(18)

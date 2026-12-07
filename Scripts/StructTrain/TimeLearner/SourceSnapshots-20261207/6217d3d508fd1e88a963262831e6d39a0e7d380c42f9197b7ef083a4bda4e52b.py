from pathlib import Path
import json,subprocess
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-audited-response-timing-validation-ar12';o=b/'jobs/windows-audited-response-timing-validation-ar12'
ps="$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder([string][char]92).GetTask('TimeLearner-original-audit.json');@{state=$t.State;last_result=$t.LastTaskResult;instances=$t.GetInstances(0).Count;actions=@($t.Definition.Actions|%{@{path=$_.Path;arguments=$_.Arguments;working=$_.WorkingDirectory}})}|ConvertTo-Json -Depth 4 -Compress"
p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,check=True,timeout=20);r=dict(task=json.loads(p.stdout.decode('utf-8-sig')),owned_process_created=(c/'process/owned-process.json').exists(),result_created=(o/'validation/result.json').exists())
for name in ('terminal.json','exception.json'):
 p=c/name
 if p.is_file():r[name]=json.loads(p.read_bytes())
print(json.dumps(r))

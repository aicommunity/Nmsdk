from pathlib import Path
import hashlib,json
b=Path('C:/Projects/TimeLearnerWorker/jobs/windows-measured-count-native114-a2/native-gate')
p=b/'process/stdout.log';lines=p.read_text(errors='replace').splitlines();selected=[]
for i,line in enumerate(lines):
 if line.startswith('[ RUN      ] NativeMeasuredCount.'):
  end=next((j+1 for j in range(i+1,len(lines)) if lines[j].startswith('[  FAILED  ]') or lines[j].startswith('[       OK ]')),min(i+60,len(lines)))
  selected.append(lines[i:end])
print(json.dumps(dict(context=selected,measured_count_output_exists=(b/'native-composite/measured-count').exists(),
 stdout_size=p.stat().st_size,stdout_observation_sha256=hashlib.sha256(p.read_bytes()).hexdigest())))

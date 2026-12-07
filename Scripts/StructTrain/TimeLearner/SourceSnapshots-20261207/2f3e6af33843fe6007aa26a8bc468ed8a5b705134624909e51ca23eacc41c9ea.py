from pathlib import Path
import json, xml.etree.ElementTree as ET, hashlib
base=Path('C:/Projects/TimeLearnerWorker')
job=base/'jobs/windows-delay-candidate-native132-av26'
rows=[]
for p in job.rglob('*.xml'):
    if '.private' in str(p):
        continue
    try:
        root=ET.fromstring(p.read_bytes())
    except ET.ParseError:
        continue
    for case in root.iter('testcase'):
        failures=[dict(tag=f.tag,message=f.get('message'),text=f.text) for f in case if f.tag in ('failure','error')]
        if failures:
            rows.append(dict(file=str(p.relative_to(base)),test=case.attrib,failures=failures))
stdout=job/'native-gate/process/stdout.log'
lines=stdout.read_text(encoding='utf-8',errors='replace').splitlines()
segments=[]
for i,line in enumerate(lines):
    if '[ RUN      ] TimeLearnerDelayOwnership.' in line and 'ConnectedDatasetOwnership' in line:
        end=next((j+1 for j in range(i+1,len(lines)) if '[  FAILED  ]' in lines[j] or '[       OK ]' in lines[j]),min(i+50,len(lines)))
        segments.append(lines[i:end])
print(json.dumps(dict(kind='actual_native_Delay_connected_failure_details',failures=rows,public_stdout_segments=segments)))

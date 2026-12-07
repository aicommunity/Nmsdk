from pathlib import Path
import json,xml.etree.ElementTree as ET
b=Path('C:/Projects/TimeLearnerWorker/jobs/windows-terminal-physical-data8-native81-a3/native-gate');v=dict(files=[dict(path=p.relative_to(b).as_posix(),bytes=p.stat().st_size) for p in b.glob('*') if p.is_file()],failures=[])
for p in b.rglob('*.xml'):
 if p.stat().st_size>2*1024**2:continue
 try:r=ET.parse(p).getroot()
 except ET.ParseError:continue
 for c in r.iter('testcase'):
  for f in list(c.findall('failure'))+list(c.findall('error')):
   v['failures'].append(dict(file=str(p),test=c.attrib,message=f.attrib.get('message'),text=f.text))
p=b/'process/stdout.log'
if p.exists():v['stdout_start']=p.read_text(encoding='utf-8',errors='replace')[:6500]
print(json.dumps(v))

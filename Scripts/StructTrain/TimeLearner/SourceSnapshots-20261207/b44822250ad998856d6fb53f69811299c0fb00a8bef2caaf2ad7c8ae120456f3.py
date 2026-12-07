from pathlib import Path
import json,xml.etree.ElementTree as ET
b=Path('C:/Projects/TimeLearnerWorker/jobs/windows-terminal-physical-data8-native78-a1/native-gate')
tree=ET.fromstring((b/'native.xml').read_bytes());rows=[]
selected={'NativeJointCapacitance.ClassicRollback','NativeJointCapacitance.BranchRollback','NativeTerminalSelection.ClassicFailedAttachmentRetainsOriginalModel'}
for node in tree.iter('testcase'):
    name=node.attrib.get('classname','')+'.'+node.attrib.get('name','')
    if name not in selected:continue
    rows.append(dict(id=name,failures=[dict(attributes=f.attrib,text=f.text) for f in node if f.tag in ('failure','error')]))
assert len(rows)==3
print(json.dumps(dict(failures=rows,source_xml=str(b/'native.xml'))))

import pathlib, xml.etree.ElementTree as ET
root=pathlib.Path(r'Bin/Configs/SpikeSamples/StructTrain/TimeLearnerMatrix')
for rel in [r'W37/inputs/W37_CL25_PACKB_N0/Train/Parameters_00.xml',r'W13/inputs/W13_HIST_ltz25_preinh/Train/Parameters_00.xml']:
 f=root/rel; tree=ET.parse(f); print('\nCASE',rel)
 def walk(e,path):
  name=e.tag+'['+e.attrib.get('Class','')+']'; path=path+[name]
  cap=e.find('Capacity')
  if cap is not None:
   print(' / '.join(path[-5:]),'C',cap.text,'R',e.findtext('Resistance'),'Rrest',e.findtext('RestingResistance'),'Rfb',e.findtext('FBResistance'))
  for c in list(e): walk(c,path)
 walk(tree.getroot(),[])

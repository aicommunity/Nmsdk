import json,hashlib,sys,xml.etree.ElementTree as ET
from pathlib import Path
q=json.loads((Path(__file__).parent/'request.json').read_bytes());source=Path(q['source']);out=Path(q['output']);sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.tree_primary_bundle import create,restore
original=out/'original';original.mkdir()
history=b'<History Size="3"><save_point_1 UserName="operator" UserId="7" Time="01.12.2026_10.00.00"/><save_point_2 UserName="operator" UserId="7" Time="01.12.2026_10.01.00"/><save_point_3 UserName="operator" UserId="7" Time="01.12.2026_10.02.00"/></History>\r\n'
# Explicit closed save-point fixture, not a GUI SaveProject execution.
model=b'<Model exact="1.0e-09"/>\r\n';parameters=b'<Parameters Rs="-0.0"/>\r\n'
expected={}
for i in range(1,4):
 p=original/('save_point_'+str(i));p.mkdir()
 for name,data in [('Model.xml',model),('Parameters.xml',parameters),('States.xml',('<States tick="%s"/>\r\n'%i).encode())]:
  (p/name).write_bytes(data);expected[(p/name).relative_to(original).as_posix()]=data
(original/'History.xml').write_bytes(history);expected['History.xml']=history
packed=create({'project':original},out/'packed',maximum_files=20,maximum_bytes=1024**2)
assert packed['verification']['unique_content_files']==6,packed
assert packed['source_namespace_unchanged'] and packed['source_files_deleted']==0
restore(out/'packed/result.json',out/'restored')
restored=out/'restored/project';actual={p.relative_to(restored).as_posix():p.read_bytes() for p in restored.rglob('*') if p.is_file()}
assert actual==expected
h=ET.fromstring(actual['History.xml']);assert h.attrib['Size']=='3' and [n.tag for n in h]==['save_point_1','save_point_2','save_point_3']
assert [n.attrib['Time'] for n in h]==['01.12.2026_10.00.00','01.12.2026_10.01.00','01.12.2026_10.02.00']
assert all((original/p).read_bytes()==v for p,v in expected.items())
report=dict(kind='recording_project_history_validation',schema_version=1,execution='completed',testsRun=1,test_ids=['ProjectHistory.ThreeLogicalSavePointsSurviveExactContentDeduplication'],failures=[],errors=[],skipped=[],logical_files=len(expected),unique_content_files=6,all_original_bytes_preserved=True,all_logical_save_points_preserved=True,history_attributes_preserved=True,changed_states_not_deduplicated=True,source_files_deleted=0,scope='Closed save-point trees exercising production R0 create/restore. Does not execute GUI UApplication::SaveProject.',full_R1_R4_acceptance=False,scientific_verdict=None)
(out/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')

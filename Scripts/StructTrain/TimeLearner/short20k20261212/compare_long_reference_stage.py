"""Use retained independent audits to locate old200ms failure after references."""
import sys,subprocess,json
from pathlib import Path
sys.dont_write_bytecode=True
code='''import sys,json,hashlib
from pathlib import Path
B=Path('/home/user/dendr-timelearner2');H=Path('/home/user/timelearner-refactor');M=Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Work');S=M/'sdk/short20k-sdk-20261212-a1';O=B/'readbacks/short20k-long-reference-stage-20261212-a1';assert not O.exists();O.mkdir();sys.path.insert(0,str(S))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
old=B/'readbacks/train-dtl2_classic_span200_c1000pf_ns_canonical_b2048_b-f2000-q20261210-a1-elder/source/cases/train';new=M/'readbacks/short20k-reference-screen-b2-20261212-a4/cases/short20k-ref-classic-ns-c1000pf-d200';main=Reservations.open_existing(H/'resource-reservations.sqlite3');lease=main.reserve('dtl2-short20k-long-reference-stage-20261212-a1',[dict(path=str(p),access=a) for p,a in ((old,'read'),(new,'read'),(S,'read'),(O,'write'))],ttl_seconds=600,demands=dict(memory_bytes=1024**3,disk_bytes=32*1024**2,slots=1))
try:
 rows=[]
 for frequency,path in [(2000,old/'independent-training.json'),(20000,new/'independent-references.json')]:
  assert path.stat().st_size<2*1024**2;raw=path.read_bytes();proof=json.loads(raw);source=proof['training_audit']['source_audit'];groups=source['composite_measurements']['groups'];refs=[g for g in groups if g['purpose']=='reference'];assert len(refs)==4 and all(g['consumed'] and g['measured'] and g['geometry_validity']=='valid' and g['geometry_recomputed'] for g in refs)
  rows.append(dict(frequency_hz=frequency,source=dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),reference_groups=refs,other_groups=[{k:g[k] for k in ('purpose','input_index','consumed','measured','geometry_validity') if k in g} for g in groups if g['purpose']!='reference'],logical_groups=source['logical_groups'],native_probes=source['native_probes'],model_revision=source['model_revision']))
 result=dict(kind='dendr_timelearner2_short20k_long_reference_stage_comparison',schema_version=1,execution='completed',validity='valid',condition='Classic/Ns/1000pF/200ms/canonical',sources=rows,four_references_already_valid_at2000=True,frequency_rescue_of_references_proven=False,actual_input_event_equivalence_reaudited_here=False,Native_calls=0,new_scientific_windows=0,positive_owned_Main=True)
finally:main.release(lease['token'],note='Retained independent reference-stage audits read; no Native/model windows')
(O/'terminal.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-J','user@10.245.1.12','user@10.245.1.11','python3 -B -'],input=code,capture_output=True,text=True,timeout=60,creationflags=0x08000000);assert r.returncode==0,r.stderr;p=Path(__file__).with_name('long-reference-stage.json');p.write_bytes((json.dumps(json.loads(r.stdout),indent=2)+'\n').encode());v=json.loads(r.stdout);print(json.dumps([dict(frequency_hz=x['frequency_hz'],logical_groups=x['logical_groups'],native_probes=x['native_probes'],other_groups=x['other_groups']) for x in v['sources']]))

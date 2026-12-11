import sys,os,json,hashlib,ctypes,struct
from pathlib import Path
c=Path(__file__).parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);source=Path(q['source']);corpus=Path(q['corpus']);sys.path.insert(0,str(source))
ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
ctypes.windll.kernel32.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_ulong]
assert ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
from Scripts.StructTrain.TimeLearner import tree_primary_bundle
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.native_evidence import load,audit_probe,EvidenceError
from Scripts.StructTrain.TimeLearner.recording_convert import convert,file_hash
from Scripts.StructTrain.TimeLearner.trace_io import probe_rows
m=json.loads((corpus/'manifest.json').read_bytes());s=json.loads((corpus/'SHA256SUMS.json').read_bytes())
for n,sha in s.items():assert file_hash(corpus/n)==sha,n
assert json.loads((corpus/'bundle.json').read_bytes())=={k:m[k] for k in ('members','archive_bytes','archive_sha256')}
restore_native_bundle(corpus/'bundle.json',out/'original')
original=out/'original';converted=out/'converted';converted.mkdir();rows=[]
def scorer(packet,path):
 try:return dict(result=audit_probe(packet,path))
 except EvidenceError as e:return dict(refused=str(e))
for relative,record in sorted(m['members'].items()):
 if not relative.endswith('.csv'):continue
 path=original/relative;packet_path=path.with_suffix('.json');assert packet_path.relative_to(original).as_posix() in m['members']
 packet=load(packet_path);target=converted/Path(relative).with_suffix('');target.parent.mkdir(parents=True,exist_ok=True)
 options=dict(layout='native-probe-csv',expected_sha256=record['sha256'],packet_path=packet_path)
 dry=convert(path,target,dry_run=True,**options);assert not target.exists()
 receipt=convert(path,target,**options);container=target/'recording.nmrec'
 old_audit=scorer(packet,path);new_audit=scorer(packet,container);assert old_audit==new_audit,(relative,old_audit,new_audit)
 # Both independent reading and converter's own streaming roundtrip must agree.
 def bits(trace):
  digest=hashlib.sha256();samples=iter(probe_rows(trace,packet));header=next(samples);count=0
  for row in samples:
   digest.update(struct.pack('<'+'d'*len(row),*[float(v) for v in row]));count+=1
  return dict(header=header,samples=count,sha256=digest.hexdigest())
 old_bits=bits(path);new_bits=bits(container);assert old_bits==new_bits and old_bits['sha256']==receipt['decoded_binary64_sha256']
 rows.append(dict(source=relative,source_sha256=record['sha256'],packet_sha256=file_hash(packet_path),container=container.relative_to(converted).as_posix(),container_sha256=file_hash(container),samples=receipt['samples'],audit=old_audit,decoded=old_bits))
 if len(rows)%50==0:print(json.dumps(dict(converted=len(rows),samples=sum(r['samples'] for r in rows))),flush=True)
assert len(rows)==q['expected_probe_pairs']
# Preserve original lexical bytes as R0 alongside every converted object.
captured=out/'captured';captured.mkdir();result=tree_primary_bundle.create({'original':original,'converted':converted},captured/'tree',maximum_files=4000,maximum_bytes=1024**3)
restored=out/'restored';tree_primary_bundle.restore(captured/'tree/result.json',restored)
for relative,record in m['members'].items():
 p=restored/'original'/relative;assert p.stat().st_size==record['bytes'] and file_hash(p)==record['sha256'],relative
for row in rows:
 packet=load((restored/'original'/row['source']).with_suffix('.json'));container=restored/'converted'/row['container']
 assert file_hash(container)==row['container_sha256'] and scorer(packet,container)==row['audit']
for relative,record in m['members'].items():assert file_hash(original/relative)==record['sha256'],'source changed'
report=dict(kind='full_historical_probe_migration',schema_version=1,execution='completed',source_commit=q['source_commit'],corpus_sha256=m['archive_sha256'],original_members=len(m['members']),conversions=len(rows),samples=sum(r['samples'] for r in rows),conversions_detail=rows,original_bytes_preserved=True,local_R0_restore_and_scoring_equal=True,Data4_publication_completed=False,plotting_completed=False,full_R1_R4_acceptance=False,scientific_verdict=None)
(out/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='conversions_detail'}),flush=True)

from pathlib import Path
import datetime,json
b=Path('C:/Projects/TimeLearnerWorker');r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),matching_sources=[])
for c in sorted((b/'controls').iterdir()):
 p=c/'specification.json'
 if not p.is_file()or p.stat().st_size>128000:continue
 try:s=json.loads(p.read_bytes())
 except Exception:continue
 if s.get('kind')!='timelearner_prepared_physical_replay':continue
 output=Path(s['output']);p=output/'terminal.json'
 if not p.is_file()or p.stat().st_size>64000:continue
 t=json.loads(p.read_bytes())
 if t.get('model_revision')=='007f82de139e7c4e3bfdbc7a8351b306003dcd8eeb39854e66b3ec39ee8b6970':r['matching_sources'].append(dict(controls=str(c),specification=s,terminal=t,process_result=json.loads((output/'process-result.json').read_bytes())))
print(json.dumps(r,allow_nan=False))

"""Recompute the archived study without the build or the console."""
import tempfile,hashlib
import study,analyze,causes
from study import *
def verify():
 files=json.loads((old/'version.json').read_text())['files']
 with tempfile.TemporaryDirectory() as folder:
  path=Path(folder).resolve()
  study.root=analyze.root=path
  study.report=path
  with zipfile.ZipFile(report/'traces.zip') as archive:
   for name in archive.namelist():
    dest=(path/name).resolve()
    assert dest.is_relative_to(path)
    dest.parent.mkdir(exist_ok=True,parents=True)
    dest.write_bytes(archive.read(name))
  records=list(path.glob('*/result.json'))
  assert len(records)==231
  for f in records:
   j=json.loads(f.read_text())
   assert j['exit']==0 and j['exe']==files['NeuroModelerConsole.exe' if j['stock'] else 'APValidation.exe']
  diagnose()
  causes.compare()
  for name in ['step.csv','kernel.csv','model-check.csv','causes.csv']:
   assert (path/name).read_text(encoding='utf-8-sig')==(report/name).read_text(encoding='utf-8-sig')
  analyze.restore()
  analyze.T=predict()
  with (report/'runs.csv').open(encoding='utf-8-sig') as file:
   data=list(csv.DictReader(file))
  assert len(data)==182
  for d in data:
   a=analyze.analyze(d['key'],d['mode'],int(d['rep']))
   assert all(str(a[f])==v for f,v in d.items()),d
  print('Verified 231 console processes, 182 training traces including 26 archived controls')
if __name__=='__main__':verify()

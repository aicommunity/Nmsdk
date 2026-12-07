from pathlib import Path
import hashlib,json,shutil,subprocess,sys,traceback
s=Path(__file__).resolve().parent;q=json.loads((s/'request.json').read_bytes());o=s/'bootstrap.log';log=o.open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
try:
 nas=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');assert json.loads((nas/'archive.root.json').read_bytes())['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';p=nas/'operations/timelearner/windows-portable-replay-source-fr1057';raw=(p/'manifest.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==q['transport_manifest_sha256'];m=json.loads(raw);c=Path(q['owned_controls']);assert not c.exists();c.mkdir()
 for n in ['.gitattributes','worker.py','request.json','origin-inventory.json','dispatch-command.txt']:(c/n).write_bytes((s/n).read_bytes())
 for n,r in m['files'].items():
  b=(p/n).read_bytes();assert(len(b),hashlib.sha256(b).hexdigest())==(r['bytes'],r['sha256']);(c/n).write_bytes(b)
 for a in [['init','-b','codex/portable-replay-build-'+q['attempt']],['config','user.name','TimeLearner worker'],['config','user.email','timelearner@localhost'],['config','gc.auto','0'],['config','maintenance.auto','false'],['add','.'],['commit','-qm','Freeze portable saved-model replay build with full exact source namespace under actual User']]:
  r=subprocess.run(['git','-C',str(c),*a],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);assert not r.returncode,r.stderr.decode(errors='replace')
 (s/'owned-controls.json').write_text(json.dumps(dict(path=str(c),commit=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD'],creationflags=subprocess.CREATE_NO_WINDOW).decode().strip())))
 with(s/'worker-stdout.log').open('xb')as out,(s/'worker-stderr.log').open('xb')as err:r=subprocess.run([sys.executable,'-B','-X','utf8',str(c/'worker.py')],stdout=out,stderr=err,timeout=10800,creationflags=subprocess.CREATE_NO_WINDOW)
 (s/'bootstrap-closed.json').write_text(json.dumps(dict(returncode=r.returncode)));assert not r.returncode
except BaseException as e:(s/'bootstrap-failure.json').write_text(json.dumps(dict(error=str(e),traceback=traceback.format_exc())));raise

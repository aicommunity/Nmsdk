"""Synthetic, disposable media. No system installation and no network."""
import argparse
from pathlib import Path
import tempfile
import json
import subprocess
import sys
import os

p=argparse.ArgumentParser(description=__doc__)
for k in ('driver','layout','work'):
    p.add_argument('--'+k,type=Path,required=True)
args=p.parse_args()
sys.path.insert(0,str(args.layout.resolve()))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
import layout
from setup import medium

target='win-x64-qt5' if sys.platform=='win32' else 'linux-x64-qt'+os.environ.get('WIZARD_TEST_QT','5')
folder=Path(tempfile.mkdtemp(prefix='wizard-',dir=args.work))
print('Fixture',folder,flush=True)
setup=folder/('NeuroModelerSetup.exe' if sys.platform=='win32' else 'NeuroModelerSetup')
setup.write_bytes(b'Not executable. Test media only.')
(folder/'private').mkdir(mode=0o700)
(folder/'scratch').mkdir(mode=0o700)
(folder/'sentinel').write_bytes(b'unchanged')
pins=[medium(folder/f'{i:02d}',i,layout,target,setup) for i in [1,2]]
(folder/'input.txt').write_text('\n'.join(pins)+'\n',encoding='ascii')
env=os.environ.copy()
env['QT_QPA_PLATFORM']='offscreen'
env['XDG_RUNTIME_DIR']=str(folder/'scratch')
env['WIZARD_TEST_TARGET']=target
if sys.platform=='win32':
    env['QT_QPA_FONTDIR']=str(Path(os.environ.get('SystemRoot','C:/Windows'))/'Fonts')
call=subprocess.run([args.driver],cwd=folder,env=env,timeout=80,capture_output=True)
(folder/'check.log').write_bytes(call.stdout+call.stderr)
print((call.stdout+call.stderr).decode('utf-8','replace'),flush=True)
call.check_returncode()
if (folder/'sentinel').read_bytes()!=b'unchanged' or not (folder/'private/Модель/заметки.txt').is_file():
    raise RuntimeError('private user data lost')
if list((folder/'scratch').glob('.nm-download-*')):
    raise RuntimeError('download residue')
report={'driver':args.driver.name,'synthetic':True,'checks':[s for s in call.stdout.decode().splitlines() if s.startswith('ok ')],
        'network':False,'target':target}
(folder/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')

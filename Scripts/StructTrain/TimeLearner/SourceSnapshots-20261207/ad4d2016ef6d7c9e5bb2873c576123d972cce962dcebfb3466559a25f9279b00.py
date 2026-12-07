from pathlib import Path
import subprocess,sys,json,os
c=Path(__file__).resolve().parent
with open(os.devnull,'rb')as inp,(c/'launch-stdout.log').open('xb')as output,(c/'launch-stderr.log').open('xb')as error:
 r=subprocess.run([str(Path(sys.executable).with_name('python.exe')),'-B','-X','utf8',str(c/'worker.py')],stdin=inp,stdout=output,stderr=error,creationflags=subprocess.CREATE_NO_WINDOW)
(c/'launcher-result.json').write_bytes((json.dumps(dict(returncode=r.returncode,hidden_child=True,explicit_standard_handles=True))+'\n').encode())

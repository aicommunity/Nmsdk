from pathlib import Path
import os,json,hashlib,socket,traceback
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());result=dict(worker=q['worker'],hostname=socket.gethostname(),PID=os.getpid(),paths=[],purpose='shared archive access only; no model execution')
for i,raw_path in enumerate(q['roots']):
 row=dict(path=raw_path)
 try:
  root=Path(raw_path);marker=(root/'archive.root.json').read_bytes();assert hashlib.sha256(marker).hexdigest()==q['marker_sha256']
  filename=q['worker']+'-'+str(i)+'.json';payload=dict(kind='timelearner_windows_interactive_shared_archive_probe',worker=q['worker'],PID=os.getpid(),hostname=socket.gethostname(),nonce=q['nonce'],path_index=i);data=(json.dumps(payload,indent=2)+'\n').encode();p=root/q['directory']/filename
  with p.open('xb')as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
  assert p.read_bytes()==data;row.update(status='written_pending_M40_server_confirmation',filename=filename,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
 except BaseException as e:row.update(status='unavailable',error=str(e))
 result['paths'].append(row)
try:
 import matplotlib
 matplotlib.use('Agg')
 from matplotlib.backends.backend_agg import FigureCanvasAgg
 result['matplotlib']=dict(version=matplotlib.__version__,Agg_ready=True)
except BaseException as e:result['matplotlib']=dict(Agg_ready=False,error=str(e))
(c/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())

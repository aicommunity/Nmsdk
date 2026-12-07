import sys,os,runpy,json,time
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,'/home/user/Nmsdk-tools/plot-runtime-fr4/venv/lib/python3.10/site-packages')
sys.path.insert(0,'/home/user/Nmsdk-operators/closed-gallery-fr6')
os.environ['MPLCONFIGDIR']='/home/user/Nmsdk-experiments/Epoch22-followups-gallery-worker4-fr240/mpl-cache'
assert sys.argv[-2]=='--timelearner-capture-directory'
capture=Path(sys.argv[-1]);del sys.argv[-2:]
import numpy,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot
identity=dict(kind='native_runtime_capture_ready',schema_version=1,pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19])
(capture/'reader-ready-maps.txt').write_text(Path('/proc/self/maps').read_text())
tmp=capture/'capture-ready.pending';tmp.write_text(json.dumps(identity));tmp.rename(capture/'capture-ready.json')
deadline=time.monotonic()+30
while not(capture/'capture-ack.json').is_file()and time.monotonic()<deadline:time.sleep(.01)
ack=json.loads((capture/'capture-ack.json').read_bytes());assert ack==dict(identity,kind='native_runtime_capture_ack')
module=sys.argv[1];sys.argv=sys.argv[1:];runpy.run_module(module,run_name='__main__')

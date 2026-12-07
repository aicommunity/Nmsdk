from pathlib import Path
import os,sys,importlib.util
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));s=importlib.util.spec_from_file_location('retained',T/'tl-two-retained-inhibition-recognitions-20261203.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
m.one('12','Classic-Ns-Gen-next_segment','Elder-inhibition-ClassicNs-NextSeg-retained-full-audit-20261203-r1','Jump12-inhibition-ClassicNs-NextSeg-retained-recognition-20261203-r1')

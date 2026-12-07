from pathlib import Path
import os,sys,importlib.util
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));s=importlib.util.spec_from_file_location('audits',T/'tl-remaining-Off-full-audits-20261203.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
m.one('17','M40-inhibition-Branch-Rs-Gen-off-20261203-r1','Elder-inhibition-BranchRs-Off-retained-full-audit-20261203-r1','Elder-inhibition-ClassicRs-Off-retained-full-audit-20261203-r1')

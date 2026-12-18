from pathlib import Path
import sys,os
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_matrix import run
from configs import inputs
for mode in ('square','unit'):
    os.environ['AP_VARIANT']=mode
    run('Mechanism2','22','B',mode+'RC',patch={'InputPattern':'\n'.join([str(inputs['22'][0])]*5)})

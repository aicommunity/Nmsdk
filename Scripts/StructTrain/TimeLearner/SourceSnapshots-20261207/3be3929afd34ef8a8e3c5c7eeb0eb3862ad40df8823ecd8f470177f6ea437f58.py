from pathlib import Path
import sys,os,runpy
sys.dont_write_bytecode=True
sys.path.insert(0,'/home/user/Nmsdk-tools/plot-runtime-fr4/venv/lib/python3.10/site-packages')
sys.path.insert(0,'/home/user/Nmsdk-operators/closed-gallery-fr6')
os.environ["MPLCONFIGDIR"]='/home/user/Nmsdk-experiments/fourth-full-gallery-fr7/mpl-cache'
module=sys.argv[1];sys.argv=sys.argv[1:];runpy.run_module(module,run_name="__main__")

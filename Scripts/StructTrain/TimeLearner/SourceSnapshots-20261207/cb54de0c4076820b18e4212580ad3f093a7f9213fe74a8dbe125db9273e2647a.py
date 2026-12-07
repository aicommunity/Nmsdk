from pathlib import Path
import os,sys,runpy
T=Path(os.environ['TEMP']).resolve()
sys.path.insert(0,'E:/Science-Repo/nmsdk-probe-budget-boundary')
sys.argv=['fleet_status','--output',str(T/'tl-fleet-finite-last-20261203.json')]
runpy.run_module('Scripts.StructTrain.TimeLearner.fleet_status',run_name='__main__')

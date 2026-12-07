from pathlib import Path
import os,sys
sys.path.insert(0,'E:/Science-Repo/nmsdk-probe-budget-boundary')
from Scripts.StructTrain.TimeLearner.fleet_status import main
raise SystemExit(main(['--output',str(Path(os.environ['TEMP'])/'tl-fleet-further-parallel-20261201-a1.json')]))

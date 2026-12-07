from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,'C:\\Projects\\TimeLearnerWorker\\source-single-recognition-ec6877dc31d5-20261203')
from Scripts.StructTrain.TimeLearner.windows_audited_pair_recognition import run
run(Path(__file__).resolve().parent)

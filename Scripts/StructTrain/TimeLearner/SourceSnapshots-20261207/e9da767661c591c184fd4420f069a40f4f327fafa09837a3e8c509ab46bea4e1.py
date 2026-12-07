from pathlib import Path
import ast
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
for n in ['Scripts/StructTrain/TimeLearner/linux_closed_cadence_data2_archive.py','Scripts/StructTrain/TimeLearner/tests/test_closed_cadence_data2_archive.py']:
 p=R/n;ast.parse(p.read_text('utf8'),filename=str(p),feature_version=(3,10));print('syntax OK',n)

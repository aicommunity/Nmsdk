from pathlib import Path
import ast,json
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
for relative in ['Scripts/StructTrain/TimeLearner/windows_closed_primary_archive.py','Scripts/StructTrain/TimeLearner/tests/test_windows_closed_primary_archive.py']:
 p=R/relative;ast.parse(p.read_text('utf8'));print(relative,p.stat().st_size)

import ast,json
from pathlib import Path
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');names=['legacy_growth_routing_regression.py','matched_training_scientific.py','matched_physical_evaluation_scientific.py']
for n in names:ast.parse((R/'Scripts/StructTrain/TimeLearner'/n).read_text('utf8'),feature_version=(3,10))
print(json.dumps(dict(Python310_AST_parsed=names,numerical_or_native_tests_run_locally=False)))

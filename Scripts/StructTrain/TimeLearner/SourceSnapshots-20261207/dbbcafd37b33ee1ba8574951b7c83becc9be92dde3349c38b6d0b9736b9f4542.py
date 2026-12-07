import json,os,ast
from pathlib import Path
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');d=json.loads((T/'tl-corrected-routing-semantic-AB-boundary-only-20261204.json').read_bytes());d.update(scope='structural_boundary_only_no_following_burst_in_r1',following_burst_observed=False,full_acceptance=False)
(R/'Docs/StructTrain/TimeLearner/CorrectedGrowthRoutingBoundaryOnly-20261204.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
ast.parse((R/'Scripts/StructTrain/TimeLearner/legacy_growth_routing_regression.py').read_text('utf8'),feature_version=(3,10))
print('Boundary-only evidence saved; strengthened reader AST parsed.')

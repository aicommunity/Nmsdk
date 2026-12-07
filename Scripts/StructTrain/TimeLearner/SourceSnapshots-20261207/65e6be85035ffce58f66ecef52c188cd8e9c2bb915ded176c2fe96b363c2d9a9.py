from pathlib import Path
import json,os
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');T=Path(os.environ['TEMP'])
v=json.loads((R/'Docs/StructTrain/TimeLearner/ParallelExecutionCapacityGrowth-20261201.json').read_bytes())
print('capacity_keys',list(v))
for k,a in v.items():
 if isinstance(a,dict):
  for name,row in a.items():
   if isinstance(row,dict):print(k,name,'keys',list(row), 'cpu',row.get('cpu'), 'capacities',row.get('registries',row.get('capacity')))
bench=json.loads((R/'Docs/StructTrain/TimeLearner/ParallelConsoleBenchmark-20261201.json').read_bytes())
print('benchmark_keys',list(bench))
print('benchmark_summary',{k:v for k,v in bench.items()if k in ['results','stages','speedup','summary','source','request']})
baseline=json.loads(json.loads((T/'tl-cycle-Win8-BranchNs-closed-baseline-readback-20261201-20261130.json').read_bytes())['stdout'])
for name,a in baseline['cases'].items():
 p=a['proposal'];print('BranchNs_nonspiking_proposal',name,a['parameters'],{k:p[k]for k in ['status','threshold','nonspiking_proxy','full_matrix_peak_margin']},'actual_Confirmation_and_Test_still_pending')

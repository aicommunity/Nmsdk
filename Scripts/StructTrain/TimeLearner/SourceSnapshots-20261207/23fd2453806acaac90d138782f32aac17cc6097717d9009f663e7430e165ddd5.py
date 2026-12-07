from pathlib import Path
import json,ast
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner';V=D/'AlgorithmDescriptions/revision7'
q=json.loads((V/'edition-inputs.json').read_bytes());e=json.loads((D/'ScientificParallelCheckpoint-20261201-late.json').read_bytes())
assert q['DOCX_built']is False and q['released']is False
assert len(q['new_cases'])==5
for r in q['new_cases']:
 assert r['M']==len(r['tip_resistance_ohms'])==len(r['synapse_counts'])==4
 assert len(r.get('lengths',r.get('attach_positions')))==4
 if r['id'].startswith('branch-ns-'):
  key=r['recognition_evidence_key'].split('.')[-1];s=e['BranchNs_recognition']['cases'][key]['Test']
  assert s['model_revision']==r['model_revision']and s['threshold']==r['threshold']and s['source_training_outcome']==r['source_training_outcome']
  assert {k:s['counts'][k]for k in ('TP','FP','FN','TN')}==r['original_frozen_counts']
for path in q['evidence']+[q['mathematical_method_source'],q['training_method_source'],q['sequence_results_source']]:
 assert (V/path).is_file(),path
for path in ['linux_parallel_frozen_orders.py','tests/test_linux_parallel_frozen_orders.py']:
 ast.parse((R/'Scripts/StructTrain/TimeLearner'/path).read_bytes(),feature_version=(3,10))
print('V7: five cases and source links checked; new Branch/Ns identities/counts match retained receipts; DOCX remains unbuilt. Parallel source/test syntax parsed.')

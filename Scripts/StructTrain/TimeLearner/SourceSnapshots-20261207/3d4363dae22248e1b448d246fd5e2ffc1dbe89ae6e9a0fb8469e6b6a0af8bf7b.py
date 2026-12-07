from pathlib import Path
import json,subprocess
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner'
p=D/'PropertyConsumersCurrent-20261205.json';x=json.loads(p.read_bytes())
x['producer_helpers_git']=dict(root_commit='41b70ea7855335e36bcf37cd266fdeeebc37c5ee',path='Scripts/StructTrain/TimeLearner/property_drift.py',blob=subprocess.check_output(['git','-C',str(R),'rev-parse','41b70ea7855335e36bcf37cd266fdeeebc37c5ee:Scripts/StructTrain/TimeLearner/property_drift.py'],text=True).strip(),functions=['_source','_methods','_masked'])
x['derivation']='For each declared property, search whole-word identifier occurrences in masked bodies of every overload of the owning class. Bind method by component, name and body line; store UTF8 SHA256 of the full unmasked method body and sorted source occurrence lines. Constructor initializer registration remains in the declared catalog, outside this direct-body index.'
c=json.loads((D/'PropertyCurrentSourceReview-20261204.json').read_bytes())['current_declared_catalog']
assert len(x['properties'])==217 and {(r['component'],r['name'])for r in x['properties']}=={(r['component'],r['name'])for r in c['properties']}
assert all(all(u['method']in x['methods']for u in r['uses'])for r in x['properties'])
x['declared_key_set_verified_equal']=True;x['all_method_references_resolve']=True
x['scope']='Lexical direct-body/source routing index, not a call-graph reachability proof or semantic/runtime acceptance. Registration remains in the declared catalog; default, export and calculation mentions retain their different method identities. Mere occurrence does not establish an effective experiment factor.'
p.write_bytes((json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
print('All217 declared keys and direct method references verified; runtime acceptance is not claimed.')

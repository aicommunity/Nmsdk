from pathlib import Path
import json,sys
c=Path(sys.argv[1]);source=Path(sys.argv[2]);head=sys.argv[3];sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.frozen_physical_foil_study import declare_job,condition,PROTOCOL
from Scripts.StructTrain.TimeLearner.runtime import file_record
b=source.parent;old=b/'requests/s11-classic-DATA-frozen-order-elder-a1';prior=json.loads((old/'declaration.json').read_bytes());runtime=json.loads((old/'runtime.json').read_bytes());original=json.loads((Path(prior['source_manifest']).parent/'input/job.json').read_bytes())
import ast
sdk_nodes=[n.value for n in ast.walk(ast.parse((old/'supervisor.py').read_text())) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='sdk' for t in n.targets)]
assert len(sdk_nodes)==1 and isinstance(sdk_nodes[0],ast.BinOp) and isinstance(sdk_nodes[0].op,ast.Div) and isinstance(sdk_nodes[0].left,ast.Name) and sdk_nodes[0].left.id=='b' and isinstance(sdk_nodes[0].right,ast.Constant)
sdk=b/sdk_nodes[0].right.value;assert sdk.is_dir() and sdk.is_relative_to(b)
d=dict(kind='timelearner_frozen_new_foil_declaration',schema_version=1,base=str(b),actor=str(source),name=c.name,inputs=prior['inputs'],output=str(b/'readbacks'/c.name),source_original=prior['source_original'],source_export=prior['source_export'],sdk_source=str(sdk),source_manifest=prior['source_manifest'],source_manifest_sha256=prior['source_manifest_sha256'],source_comparison=prior['source_comparison'],source_comparison_sha256=prior['source_comparison_sha256'],model_revision=prior['model_revision'],threshold=prior['threshold'],worker_root=head,worker_sha256=file_record(source/'Scripts/StructTrain/TimeLearner/frozen_physical_foil_study.py')['sha256'],protocol_id=PROTOCOL,run_id='actual-classic-frozen-unseen-ISI-grid/M4/a1',reset_policy='reset_per_trial',native_memory_bytes=2*1024**3,maximum_native_wall_seconds=7200,maximum_outer_wall_seconds=10800,outer_memory_bytes=2*1024**3,minimum_free_bytes=512*1024**2,maximum_output_bytes=512*1024**2)
job,design=declare_job(original,d['run_id']);binding=condition(job,design,runtime,d);d.update(prepared_job_sha256=job['sha256'],prepared_design_sha256=__import__('Scripts.StructTrain.TimeLearner.model_identity',fromlist=['canonical_model_sha256']).canonical_model_sha256(design),condition_fingerprint=binding['condition_fingerprint'])
for name,value in [('declaration.json',d),('runtime.json',runtime),('prepared-protocol.json',dict(design=design,trials=job['trials'],job_sha256=job['sha256'],model_revision=d['model_revision'],threshold=d['threshold'],scientific_verdict=None)),('prepared-condition.json',binding)]:
 with (c/name).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')

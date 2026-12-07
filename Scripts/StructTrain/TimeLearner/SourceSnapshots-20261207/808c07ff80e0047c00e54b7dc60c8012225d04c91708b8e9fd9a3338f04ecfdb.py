from pathlib import Path
import csv, hashlib, importlib, io, json, os, subprocess, sys, unittest

source=Path(sys.argv[1]);case=Path(sys.argv[2]);output=Path(sys.argv[3]);output.mkdir()
sys.dont_write_bytecode=True;sys.path.insert(0,str(source))
test=importlib.import_module('Scripts.StructTrain.TimeLearner.tests.test_legacy_selectivity_metrics')
scorer=importlib.import_module('Scripts.StructTrain.TimeLearner.legacy_selectivity_metrics')
assert Path(scorer.__file__).resolve()==source/'Scripts/StructTrain/TimeLearner/legacy_selectivity_metrics.py'
suite=unittest.defaultTestLoader.loadTestsFromModule(test)
stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
assert result.testsRun==8 and not result.skipped and not result.errors and not result.failures,stream.getvalue()
(output/'unittest.log').write_text(stream.getvalue(),'utf8')
env=dict(os.environ,PYTHONPATH=str(source),PYTHONDONTWRITEBYTECODE='1')
def call(name,module,args,expected,contains,cwd):
 p=subprocess.run([sys.executable,'-B','-m',module,*map(str,args)],cwd=cwd,env=env,capture_output=True,text=True,timeout=40)
 (output/(name+'.stdout')).write_text(p.stdout,'utf8');(output/(name+'.stderr')).write_text(p.stderr,'utf8')
 assert p.returncode in (expected if isinstance(expected,tuple)else(expected,)),(name,p.returncode,p.stderr)
 assert all(t in p.stdout+p.stderr for t in contains),(name,p.stdout,p.stderr)
 return dict(returncode=p.returncode,stdout_sha256=hashlib.sha256(p.stdout.encode()).hexdigest())
rows=test.observations();csvpath=output/'valid.csv'
def write_csv(rows):
 with csvpath.open('w',newline='',encoding='utf8')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
write_csv(rows);calls={};module='Scripts.StructTrain.TimeLearner.legacy_selectivity_metrics'
calls['csv_valid']=call('csv-valid',module,[csvpath,'--verbose'],0,['ok_audit=1'],case)
rows[0]['complete']='0';write_csv(rows)
calls['csv_incomplete']=call('csv-incomplete',module,[csvpath,'--verbose'],0,['ok_audit=0'],case)
module='Scripts.StructTrain.Classifier.iris_replay';manifest=case/'iris_test_manifest.csv'
with manifest.open(newline='',encoding='utf-8-sig')as f:items=list(csv.DictReader(f))
assert len(items)==10
# Retained actual Iris data: evaluate its recorded ambiguity, never invent a winner.
calls['iris_retained']=call('iris-retained',module,['--project-dir',case,'--manifest',manifest],(0,2),['Samples: 10','Ambiguous multi-neuron response:'],output)
unique=output/'unique';unique.mkdir();(unique/'input_data.txt').write_bytes((case/'input_data.txt').read_bytes())
order=('Iris-setosa','Iris-versicolor','Iris-virginica')
expected=[' '.join('1'if c==row['expected_class']else'0'for c in order)for row in items]
(unique/'output_data.txt').write_text('\n'.join(expected)+'\n','utf8')
args=['--project-dir',unique,'--manifest',manifest]
calls['iris_unique']=call('iris-unique',module,args,0,['Unique correct response: 10/10'],case)
calls['iris_other_cwd']=call('iris-other-cwd',module,args,0,['Unique correct response: 10/10'],output)
assert calls['iris_unique']==calls['iris_other_cwd']
expected[0]='1 1 1';(unique/'output_data.txt').write_text('\n'.join(expected)+'\n','utf8')
calls['iris_multibit']=call('iris-multibit',module,args,2,['Ambiguous multi-neuron response: 1','Unique correct response: 9/10'],output)
expected[0]='nan 0 0';(unique/'output_data.txt').write_text('\n'.join(expected)+'\n','utf8')
calls['iris_nonfinite']=call('iris-nonfinite',module,args,1,['non-finite value'],output)
calls['iris_paths_required']=call('iris-paths-required',module,[],2,['--project-dir','--manifest'],output)
proof=dict(execution='completed',testsRun=result.testsRun,skipped=len(result.skipped),errors=len(result.errors),failures=len(result.failures),
 production_CSV_module_sha256=hashlib.sha256(Path(scorer.__file__).read_bytes()).hexdigest(),CLI_checks=calls,
 archived_scripts_executed=False,new_Native_calls=0,new_Train=False,whole_migration_attested=False,scientific_verdict=None)
(output/'result.json').write_text(json.dumps(proof,indent=2)+'\n','utf8')

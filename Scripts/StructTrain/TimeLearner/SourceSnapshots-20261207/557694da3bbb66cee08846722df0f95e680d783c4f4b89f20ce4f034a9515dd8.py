from pathlib import Path
import sys,os,json,io,time,shutil
sys.dont_write_bytecode=True
A,M=map(Path,sys.argv[1:]);sys.path.insert(0,str(A));temporary=M/'temporary';temporary.mkdir();os.environ.update(TEMP=str(temporary),TMP=str(temporary),MPLCONFIGDIR=str(M/'mpl-config'),TIMELEARNER_CLOSED_88_REPORT='D:/Projects/TimeLearnerWorker/readbacks/win8-ClassicRs-88-independent-reader-and-temporal-20261201-r3')
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
import unittest
HEAD='4188fa7749dbce937ebaa18597cb5c1df4e27d3e';before=_source_snapshot(A,HEAD);stream=io.StringIO();begun=time.monotonic();names=['Scripts.StructTrain.TimeLearner.tests.test_report_cache','Scripts.StructTrain.TimeLearner.tests.test_response_figure_labels'];suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n)for n in names);r=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);value=dict(testsRun=r.testsRun,skipped=len(r.skipped),failures=len(r.failures),errors=len(r.errors),suites=names,log=stream.getvalue(),source_commit=HEAD,Native_calls=0)
if r.testsRun==20 and not r.skipped and not r.failures and not r.errors:
 root=Path(os.environ['TIMELEARNER_CLOSED_88_REPORT']);spec=json.loads((root/'prepared/sources.json').read_bytes());rows=[row for row in spec['trials']if row['id']in['continuous-rotation4-4','reset-rotation4-4']];assert len(rows)==2;F=M/'two-targets-fixture';F.mkdir()
 for row in rows:
  p=root/'prepared'/row['observation']['path'];target=F/row['observation']['path'];target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target);assert file_record(target)['sha256']==row['observation']['sha256']
 (F/'sources.json').write_text(json.dumps(dict(kind=spec['kind'],schema_version=spec['schema_version'],trials=rows),indent=2)+chr(10),'utf8');rendered=render(F/'sources.json',M/'two-targets-figures');assert len(rendered['figures'])==2;value['two_actual_targets_rendered']=True;value['new_figures_manual_QA_pending']=True
after=_source_snapshot(A,HEAD);assert before==after;value.update(source_namespace_unchanged=True,wall_seconds=time.monotonic()-begun)
with(M/'test-report.json').open('x',encoding='utf8')as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write(chr(10))
print(json.dumps({k:v for k,v in value.items()if k!='log'}));sys.exit(0 if r.testsRun==20 and not r.skipped and not r.failures and not r.errors else 1)

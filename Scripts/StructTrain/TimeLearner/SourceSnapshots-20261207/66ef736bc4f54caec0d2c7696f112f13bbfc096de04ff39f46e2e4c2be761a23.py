from pathlib import Path
import json,os,sys,unittest
c=Path(sys.argv[1]);q=json.loads((c/'queue.json').read_bytes());root=Path(q['source']);out=Path(q['output']);sys.path.insert(0,str(root));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.tests import test_input_traversal as unit
from Scripts.StructTrain.TimeLearner.tests.test_classic_input_round_robin_cpp import ClassicInputRoundRobinCppTest
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
assert inspect(out/'process/contained')['binding']['initial_main_pid']==os.getpid()
registry=Reservations.open_existing(Path(q['base'])/'resource-reservations.sqlite3');lease=registry.reserve(q['job'],[dict(path=str(root),access='read'),dict(path=q['gtest_source'],access='read'),dict(path=str(c),access='read'),dict(path=str(out),access='write')],ttl_seconds=3900,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=3*1024**3))
(out/'reservation.json').write_text(json.dumps(lease)+'\n')
os.environ['TIMELEARNER_RR_DECISION_CPP_CONTROLS']=str(c/'cpp-controls')
from Scripts.StructTrain.TimeLearner.tests.test_n1_geometry_cpp_ab import _command
from Scripts.StructTrain.TimeLearner.runtime import file_record
framework=Path(q['gtest_source']);before=file_record(framework/'CMakeLists.txt');assert before==q['gtest_cmake']
_command(['cmake','-S',str(framework),'-B',str(out/'gtest-build'),'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_INSTALL_PREFIX='+str(out/'gtest-install'),'-DCMAKE_INSTALL_LIBDIR=lib','-DBUILD_GMOCK=OFF','-DINSTALL_GTEST=ON'],out/'gtest-configure.log',120)
_command(['cmake','--build',str(out/'gtest-build'),'--target','install','--parallel','2'],out/'gtest-build.log',600)
assert file_record(framework/'CMakeLists.txt')==before
suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromModule(unit),unittest.defaultTestLoader.loadTestsFromTestCase(ClassicInputRoundRobinCppTest)])
with(out/'tests.log').open('x',encoding='utf-8')as log:r=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
result=dict(kind='timelearner_input_traversal_cpp_python_actual_gate',testsRun=r.testsRun,failures=[dict(test=t.id(),traceback=e)for t,e in r.failures],errors=[dict(test=t.id(),traceback=e)for t,e in r.errors],skipped=[dict(test=t.id(),reason=e)for t,e in r.skipped],successful=r.wasSuccessful(),native_physics_executed=False,scientific_verdict=None)
(out/'test-result.json').write_text(json.dumps(result,indent=2)+'\n');assert r.testsRun==12 and r.wasSuccessful() and not r.skipped

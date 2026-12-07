
import pathlib,json,os,time,subprocess,sys,traceback
base=pathlib.Path('/home/user/timelearner-refactor');source=base/'source-n1-measured-refinement-normal-a1';build=base/'build-n1-measured-refinement-normal-a1';runtime=base/'runtime-s07-finite-ranking-physics-baseline-normal-a2';out=base/'readbacks/s07-finite-ranking-physics-baseline-normal-a1';out.mkdir(exist_ok=False);b=base/'readbacks/s07-finite-ranking-physics-build-baseline-normal-a2'
def write(n,v):(out/n).write_text(json.dumps(v,indent=2)+'\n')
write('owned-supervisor.json',{'pid':os.getpid(),'start_ticks':pathlib.Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19]})
try:
 owner=json.loads((b/'owned-builder.json').read_text());deadline=time.monotonic()+21600
 while not (b/'terminal.json').exists():
  if (b/'exception.json').exists():raise RuntimeError('prerequisite_build_failed')
  p=pathlib.Path('/proc',str(owner['pid']),'stat')
  if not p.exists() or p.read_text().rsplit(') ',1)[1].split()[19]!=str(owner['start_ticks']):raise RuntimeError('prerequisite_builder_missing_without_terminal')
  if time.monotonic()>deadline:raise RuntimeError('prerequisite_build_wait_budget_exhausted')
  time.sleep(2)
 terminal=json.loads((b/'terminal.json').read_text());assert terminal['execution']=='completed' and terminal['root']=='40408caac8c526a6f21214f7293b3145abed10df'
 sys.path.insert(0,str(source));from Scripts.StructTrain.TimeLearner.runtime import snapshot
 os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['ASAN_OPTIONS']='detect_leaks=0'
 manifest=snapshot(source,runtime/'Test_PulseLib_StorageComponents',runtime/'NeuroModelerConsole.ini',build/'CMakeCache.txt');write('runtime.json',manifest)
 spec=json.loads((source/'Scripts/StructTrain/TimeLearner/specs/native-finite-candidate-physics-v1.json').read_text());assert len(spec['expected_test_ids'])==4
 spec['source_root']=str(source);spec['runtime_manifest']=str(out/'runtime.json');write('specification.json',spec)
 args=['python3','-m','Scripts.StructTrain.TimeLearner','native-gate',str(out/'specification.json'),'--output',str(out/'result')]
 with (out/'stdout.log').open('xb') as so,(out/'stderr.log').open('xb') as se:
  p=subprocess.Popen(args,cwd=source,stdout=so,stderr=se)
  write('owned-cli.json',{'pid':p.pid,'start_ticks':pathlib.Path('/proc',str(p.pid),'stat').read_text().rsplit(') ',1)[1].split()[19],'arguments':args,'numeric_root':terminal['root'],'expected_tests':4})
  rc=p.wait()
 write('terminal.json',{'returncode':rc,'result_present':(out/'result/result.json').is_file()})
except BaseException as e:
 write('exception.json',{'reason':str(e),'traceback':traceback.format_exc()});raise

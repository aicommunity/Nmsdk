import pathlib,subprocess,json,os,sys,re,time,traceback
base=pathlib.Path('/home/user/timelearner-refactor');source=base/'source-capacitance-state-normal-b1';out=base/'readbacks/s07-source-clock-regression-normal-a1';out.mkdir(exist_ok=False)
def write(n,v):(out/n).write_text(json.dumps(v,indent=2)+'\n')
def ticks(pid):return pathlib.Path('/proc',str(pid),'stat').read_text().rsplit(') ',1)[1].split()[19]
write('owned-supervisor.json',{'pid':os.getpid(),'start_ticks':ticks(os.getpid()),'source':str(source),'mode':'read_only_runtime_no_build_or_checkout'})
try:
 assert subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()=='b9af8990fe56e9b1662ddaceaa8f874e5b3bb143'
 os.chdir(source);sys.path.insert(0,str(source));from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
 prior=base/'readbacks/s03-dataset-clock-lifecycle-normal-b6';assert json.loads((prior/'terminal.json').read_text())['returncodes']=={'native':0,'readers':0}
 runtime=json.loads((prior/'native-runtime.json').read_text());verify_runtime(runtime);write('native-runtime.json',runtime)
 specs=[]
 for name in ['native-finite-candidate-regression-v1.json','integrated-wall-search-native-v1.json']:specs.append(json.loads((source/'Scripts/StructTrain/TimeLearner/specs'/name).read_text()))
 ids=list(dict.fromkeys([x for s in specs for x in s['expected_test_ids']]+['NativeFiniteRanking/'+s for s in ['ClassicN0','ClassicN1','BranchN0','BranchN1']]))
 assert len(ids)==202
 spec=dict(specs[0],schema_version=2,cooperative_runtime_capture=True,source_root=str(source),runtime_manifest=str(out/'native-runtime.json'),expected_test_ids=ids,maximum_wall_seconds=10800,asan_options='')
 write('native-specification.json',spec);write('request.json',{'root':'b9af8990fe56e9b1662ddaceaa8f874e5b3bb143','runtime_source':str(prior/'native-runtime.json'),'expected':202,'scope':'Broader algorithm/configured/diagnostic/archive/inherited scheduling regression after source correction; no source/build/runtime mutations, no classification verdict.'})
 env=dict(os.environ,QT_QPA_PLATFORM='offscreen');env.pop('ASAN_OPTIONS',None)
 args=['python3','-m','Scripts.StructTrain.TimeLearner','native-gate',str(out/'native-specification.json'),'--output',str(out/'native-result')]
 with (out/'native-stdout.log').open('xb') as so,(out/'native-stderr.log').open('xb') as se:
  p=subprocess.Popen(args,cwd=source,env=env,stdout=so,stderr=se);write('owned-native-cli.json',{'pid':p.pid,'start_ticks':ticks(p.pid),'arguments':args});rc=p.wait()
 results={'native':rc}
 if rc==0:
  env=dict(env,TIMELEARNER_NATIVE_GATE_DIR=str(out/'native-result'));args=['python3','-m','unittest','Scripts.StructTrain.TimeLearner.tests.test_native_gate','-v']
  with (out/'readers.log').open('xb') as log:
   p=subprocess.Popen(args,cwd=source,env=env,stdout=log,stderr=subprocess.STDOUT);write('owned-readers-cli.json',{'pid':p.pid,'start_ticks':ticks(p.pid),'arguments':args});results['readers']=p.wait(timeout=600)
 write('terminal.json',{'execution':'completed','returncodes':results,'scientific_verdict':None})
except BaseException as e:write('exception.json',{'reason':str(e),'traceback':traceback.format_exc()});raise

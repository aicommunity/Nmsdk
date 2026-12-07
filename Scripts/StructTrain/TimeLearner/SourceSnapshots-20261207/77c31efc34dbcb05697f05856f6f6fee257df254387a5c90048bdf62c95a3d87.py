from pathlib import Path
import os,sys,subprocess,json,traceback
base=Path('/home/user/timelearner-refactor');sdk=base/'source-initial-threshold-normal-a4';build=base/'build-initial-threshold-normal-a4';runtime=base/'runtime-native-characterization-normal-a3';out=base/'readbacks/s03-native-characterization-normal-a5';out.mkdir(exist_ok=False)
def write(n,v):(out/n).write_text(json.dumps(v,indent=2)+'\n')
def git(repo,*a):return subprocess.check_output(['git','-C',str(repo),*a],text=True).strip()
write('owned-supervisor.json',{'pid':os.getpid(),'start_ticks':Path('/proc',str(os.getpid()),'stat').read_text().rsplit(') ',1)[1].split()[19]});(out/'producer.py').write_bytes(Path(__file__).read_bytes())
try:
 assert git(sdk,'rev-parse','HEAD')=='111d0b578566342a6159a50977c6bcdab9f9c647'
 rdk=sdk/'Rdk';old=git(rdk,'rev-parse','HEAD');new='10e9d05aa658dd2203c89bc84ba9166595b50014'
 changed=git(rdk,'diff','--name-only',old,new).splitlines();assert all(p.startswith('Docs/') or p=='README.md' for p in changed),changed
 assert git(rdk,'rev-parse',old+':Core')==git(rdk,'rev-parse',new+':Core')
 # Build producer and observation producer have both terminated, no job owns it.
 for name in ['s03-native-characterization-normal-a3','s03-native-characterization-normal-a4']:
  record=json.loads((base/'readbacks'/name/'owned-supervisor.json').read_text())
  try:assert Path('/proc',str(record['pid']),'stat').read_text().rsplit(') ',1)[1].split()[19]!=record['start_ticks']
  except FileNotFoundError:pass
 git(rdk,'checkout','--detach',new);assert not git(sdk,'status','--porcelain','--untracked-files=no')
 sys.path.insert(0,str(sdk));os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['ASAN_OPTIONS']='detect_leaks=0'
 for k in ['LD_LIBRARY_PATH','QT_PLUGIN_PATH']:os.environ.pop(k,None)
 from Scripts.StructTrain.TimeLearner.runtime import snapshot
 write('closure-correction.json',{'old_rdk':old,'new_rdk':new,'changed_paths':changed,'identical_core_tree':True,'cpp_rebuild_required':False,'prior_failed_attempts_preserved':True})
 write('runtime.json',snapshot(sdk,runtime/'NeuroModelerConsole',runtime/'NeuroModelerConsole.ini',build/'CMakeCache.txt'))
 write('terminal.json',{'status':'built','root':git(sdk,'rev-parse','HEAD')})
except BaseException as e:write('exception.json',{'reason':str(e),'traceback':traceback.format_exc()});write('terminal.json',{'status':'not_accepted'})
print('CLOSED',flush=True)

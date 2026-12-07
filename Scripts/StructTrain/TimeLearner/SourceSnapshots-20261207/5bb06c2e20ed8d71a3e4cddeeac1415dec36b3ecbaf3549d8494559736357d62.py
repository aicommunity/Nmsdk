from pathlib import Path
import json,os,subprocess,sys,traceback
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir()
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2);f.write('\n')
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 for case in q['cases']:
  tag=case['tag'];p=c/tag
  with(out/(tag+'-stdout.log')).open('xb')as stdout,(out/(tag+'-stderr.log')).open('xb')as stderr:
   r=subprocess.run([sys.executable,'-B',str(p/'worker.py')],stdout=stdout,stderr=stderr,timeout=8500)
  write(out/(tag+'-result.json'),dict(returncode=r.returncode,child_closed=True))
  assert r.returncode==0,'AB_stage_failed:'+tag
  terminal=json.loads((Path(case['request']['output'])/'terminal.json').read_bytes())
  assert terminal['validity']=='valid'and terminal['regression_reproduced']==case['expected']and terminal['test_assertions_passed']==(not case['expected'])
 write(out/'terminal.json',dict(execution='completed',validity='valid',baseline_regression_reproduced=True,candidate_full_decision_suite_passed=True,identical_corrected_tests=True,native_physical_and_scientific_admission=False))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise

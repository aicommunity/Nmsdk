from pathlib import Path
import json,os,subprocess,sys,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2);f.write('\n')
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));exec(compile((c/'prepare.py').read_bytes(),'prepare.py','exec'));source=prepare_actor(q['actor'],q['transport']);write(out/'prepared.json',source);sys.path.insert(0,q['actor']);from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 before=_source_snapshot(Path(q['actor']),source['commit']);write(out/'source-before.json',before)
 with(out/'unittest.log').open('xb')as f:r=subprocess.run([sys.executable,'-B','-m','unittest','-v',*q['modules']],cwd=q['actor'],stdout=f,stderr=subprocess.STDOUT,timeout=600)
 write(out/'unit-result.json',dict(returncode=r.returncode,modules=q['modules']));assert r.returncode==0;assert _source_snapshot(Path(q['actor']),source['commit'])==before;write(out/'source-after.json',before);write(out/'terminal.json',dict(execution='completed',validity='valid',unit_checks_passed=True,Windows_actual_staging_not_yet_verified=True,new_native_execution=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise

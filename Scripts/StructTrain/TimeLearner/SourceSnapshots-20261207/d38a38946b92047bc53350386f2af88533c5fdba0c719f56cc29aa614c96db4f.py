from pathlib import Path
import subprocess,json,sys,os,shutil
c=Path(__file__).resolve().parent;r=json.loads(Path('C:/Projects/TimeLearnerWorker/controls/classic-repaired-cap24-win14-fr395/runtime.json').read_bytes());rows=[]
for label,p in [('manifest',Path(r['windows_source_root'])),('resolved',Path(r['windows_source_root']).resolve()),('canonical',Path('C:/Projects/TimeLearnerWorker/source-structured-types-fr139'))]:
 result=subprocess.run(['git','-C',str(p),'rev-parse','--show-toplevel'],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW);rows.append(dict(label=label,path=str(p),exists=p.is_dir(),returncode=result.returncode,stdout=result.stdout,stderr=result.stderr))
report=dict(python=sys.executable,git=shutil.which('git'),relevant_environment={k:os.environ.get(k)for k in['GIT_DIR','GIT_COMMON_DIR','GIT_WORK_TREE','HOME','USERPROFILE']},rows=rows,model_calculation=False);(c/'result.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())

from pathlib import Path
import subprocess,os,json
R=Path('E:/Science-Repo/nmsdk-git').resolve(strict=True);rows=[]
for rel in ['Reports/TimeLearner/ConsoleDiagnostics','Reports/TimeLearner']:
 p=R/rel;assert p.is_relative_to(R)and p.resolve(strict=False)==p
 tracked=subprocess.check_output(['git','-C',str(R),'ls-files','--',rel],env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'},text=True)
 if p.is_dir()and not tracked.strip()and not list(p.iterdir()):p.rmdir();rows.append(str(p))
D=Path('E:/OneDrive/Science/AI/AIMI/Doktorat-TimeLearner/_Maintenance/2026-12-06-storage-cleanup');(D/'empty-main-report-directories-retired.json').write_text(json.dumps(dict(directories=rows,files_removed=0,user_tracked_files_modified=False),ensure_ascii=False,indent=2),'utf8')
print(json.dumps(dict(empty_directories_retired=rows)))

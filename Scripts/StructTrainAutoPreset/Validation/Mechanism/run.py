from pathlib import Path
import os,sys,subprocess,shutil
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_matrix import work,build,keys,run,sha
folder=work/'Mechanism2'
def job(args):
    variant,key=args
    subprocess.run([sys.executable,'-X','utf8',__file__,'one',variant,key],env=dict(os.environ,AP_VARIANT=variant),check=True)
if __name__=='__main__':
    if sys.argv[1]=='one':
        variant,key=sys.argv[2:]
        unit=variant in ('unit','square')
        run('Mechanism2',key,'B' if unit else 'C',variant,patch={'UseAutoPreset':0} if unit else None)
    else:
        dest=folder/'runtime'
        if not dest.exists():
            shutil.copytree(work/'III/runtime',dest)
            shutil.copyfile(build/'Mechanism.exe',dest/'APValidation.exe')
        assert sha(build/'Mechanism.exe')==sha(dest/'APValidation.exe')
        jobs=[(v,'22') for v in ['unit','square','native']]
        if sys.argv[1]=='pilot':jobs+=[(v,'22') for v in ['D','DS','DT']]
        if sys.argv[1]=='all':
            jobs+=[(v,k) for k in keys for v in ['D','DS','DT']]
            jobs+=[(v,k) for k in ['22','37','111'] for v in ['partial','DSstrong']]
        if sys.argv[1]=='strong':jobs=[('DSstrong',k) for k in keys if k not in ('22','37','111')]
        with ThreadPoolExecutor(5) as pool:list(pool.map(job,jobs))

from pathlib import Path
import subprocess,json,hashlib,os,datetime
p=Path('C:/Projects/TimeLearnerWorker/controls/branchns-win14-interactive-admission-20261130')
r={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid()}
z=subprocess.run(['git','-C','C:/Projects/TimeLearnerWorker/source-structured-types-fr139','rev-parse','HEAD'],capture_output=True,text=True,timeout=15);r['git']={'returncode':z.returncode,'stdout':z.stdout,'stderr':z.stderr}
try:r['archive_marker_sha256']=hashlib.sha256(Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive/archive.root.json').read_bytes()).hexdigest()
except Exception as e:r['archive_error']=str(e)
(p/'readback.json').write_text(json.dumps(r,indent=2)+'\n','utf8')

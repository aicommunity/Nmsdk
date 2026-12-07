from pathlib import Path
import sys,json,os,hashlib,tarfile,stat,datetime,subprocess
control=Path(__file__).parent;spec=json.loads((control/'specification.json').read_bytes());source=Path(spec['source']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,ALIASES
from Scripts.StructTrain.TimeLearner.runtime import file_record
output=Path(spec['output']);owner=inspect(output/'process/contained');binding=owner['binding'];ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19]
assert binding['initial_main_pid']==os.getpid() and binding['initial_start_ticks']==ticks and Path('/proc/self/cgroup').read_text().strip()=='0::'+binding['control_group']
assert subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD']).decode().strip()==spec['tool_commit'];assert not subprocess.check_output(['git','-C',str(source),'status','--porcelain','--untracked-files=no'])
registry=Reservations.open_existing(Path(spec['base'])/'resource-reservations.sqlite3');lease=registry.reserve(spec['job_id'],[dict(path=p,access='read')for p in [*spec['roots'].values(),str(control),str(source)]]+[dict(path=str(output),access='write')],ttl_seconds=5400,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=4*1024**3))
(output/'reservation.json').write_text(json.dumps(lease,indent=2)+'\n');os.nice(10)

from Scripts.StructTrain.TimeLearner.prepared_diagnostic_report import render
reports={}
for phase in ('baseline','threshold'):
 audit=Path(spec['roots']['recognition-controls'])/phase/'independent-audit.json'
 result=render(audit,output/phase,source)
 pngs=list((output/phase).rglob('*.png'));assert result['all_patterns_and_somas_rendered']and result['full_observation_windows']and not result['downsampling']and result['trial_count']==8
 reports[phase]=dict(report=file_record(output/phase/'report.json'),index=file_record(output/phase/'index.html'),png_count=len(pngs),trial_count=8,soma_count=result['soma_count'],counts=result['counts'],all_patterns_and_somas_rendered=True,visual_acceptance_complete=False)
result=dict(kind='timelearner_stopped_classic_diagnostic_visual_reports',schema_version=1,reports=reports,full_native_input_overlay=True,full_observation_windows=True,downsampling=False,visual_acceptance_complete=False,publication_ready=False,scientific_verdict=None)
(output/'collection-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

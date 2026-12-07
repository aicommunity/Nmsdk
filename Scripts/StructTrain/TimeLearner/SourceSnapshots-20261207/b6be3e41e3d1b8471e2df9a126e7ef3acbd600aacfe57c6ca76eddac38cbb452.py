import sys,json,subprocess
sys.path.insert(0,'E:/Science-Repo/nmsdk-composite-recovery')
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
from pathlib import Path
r=Path('E:/Science-Repo/nmsdk-composite-recovery');t=Path(r'C:/Users/BAKHSH~1/AppData/Local/Temp');sha=subprocess.check_output(['git','-C',str(r),'rev-parse','929dbc176'],text=True).strip();prev=json.loads((t/'shared-export-sdk-root-a1.json').read_text());v=build_projection(r,sha,prev['prefixes'],t/'finalization-data-sdk-root-a1.pack');(t/'finalization-data-sdk-root-a1.json').write_text(json.dumps(v,sort_keys=True));print(json.dumps({'commit':sha,'files':v['selected_files'],'pack':v['pack']}))

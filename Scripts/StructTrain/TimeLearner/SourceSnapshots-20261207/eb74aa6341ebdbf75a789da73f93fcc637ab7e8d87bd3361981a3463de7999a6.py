import sys,json,subprocess
sys.path.insert(0,'E:/Science-Repo/nmsdk-composite-recovery')
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
from pathlib import Path
r=Path('E:/Science-Repo/nmsdk-composite-recovery');t=Path(r'C:/Users/BAKHSH~1/AppData/Local/Temp');sha=subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip();v=build_projection(r,sha,['Docs/StructTrain/TimeLearner/ValidationPlans/ElderFinalizationDataSdkA1-20261112/'],t/'elder-finalization-data-sdk-controls-a1.pack');(t/'elder-finalization-data-sdk-controls-a1.json').write_text(json.dumps(v,sort_keys=True));print(json.dumps({'commit':sha,'files':v['selected_files'],'pack':v['pack']}))

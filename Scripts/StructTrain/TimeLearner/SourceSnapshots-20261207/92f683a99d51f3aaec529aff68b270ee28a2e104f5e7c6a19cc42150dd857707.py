from pathlib import Path
import json
root=Path('C:/Projects/TimeLearnerWorker/source-terminal-physical-data8-win-a1/Rdk')
names=('Core/Engine/UContainer.cpp','Core/Engine/UModule.cpp','Core/Engine/UProperty.h','Core/Engine/UIProperty.cpp','Core/Engine/UIProperty.h')
files={}
for name in names:
    p=root/name
    if p.is_file() and p.stat().st_size<1024**2:files[name]=p.read_text(encoding='utf-8')
print(json.dumps(dict(commit='de4134235c0dcb8b91fd9a43b267348ad1a163ca',files=files)))

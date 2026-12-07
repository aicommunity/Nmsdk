from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker');r=b/'runtime-physical-threshold-DATA3-sdk43-win-dg21';print(json.dumps(dict(runtime=str(r),executables=[dict(name=p.name,bytes=p.stat().st_size)for p in r.glob('*.exe')],native_controls=[p.name for p in(b/'controls').glob('*native*dh15*')])))

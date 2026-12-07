from pathlib import Path
import json,subprocess
s=Path('C:/Projects/TimeLearnerWorker/source-json-transport-a1');r=subprocess.run(['git','-C',str(s),'read-tree','80059519dc15b9bd23c22456bf166a3903d7cec7'],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);print(json.dumps({'returncode':r.returncode,'stdout':r.stdout.decode(errors='replace')[-1000:],'stderr':r.stderr.decode(errors='replace')[-1000:]}))

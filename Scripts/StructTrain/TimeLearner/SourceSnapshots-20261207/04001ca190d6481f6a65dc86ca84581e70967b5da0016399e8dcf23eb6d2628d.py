from pathlib import Path
import importlib.util,json,shutil,sys
base=Path('C:/Projects/TimeLearnerWorker')
print(json.dumps(dict(python=sys.executable,dependencies={n:importlib.util.find_spec(n) is not None for n in ('matplotlib','PIL','numpy')},git=shutil.which('git'),disk_free=shutil.disk_usage(base).free,source_prepare_started=False,model_execution_started=False)))

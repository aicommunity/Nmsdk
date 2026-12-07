from pathlib import Path
import importlib.util,json,sys
b=Path('C:/Projects/TimeLearnerWorker');print(json.dumps(dict(python=sys.executable,matplotlib_available=importlib.util.find_spec('matplotlib')is not None,numpy_available=importlib.util.find_spec('numpy')is not None,pillow_available=importlib.util.find_spec('PIL')is not None)))

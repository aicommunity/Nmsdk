import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode=True
own=Path(r'C:\Projects\nmsdk-axone-control\p8-peer698-source-01')
sys.path.insert(0,str(own))
spec=importlib.util.spec_from_file_location('activity_wrapper698',own/'p8_activity_production.py')
module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
if __name__=='__main__':raise SystemExit(module.main(own,698,Path(__file__)))
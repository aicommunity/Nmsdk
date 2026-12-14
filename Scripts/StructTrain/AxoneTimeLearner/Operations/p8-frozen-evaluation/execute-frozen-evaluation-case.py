import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode=True
own=Path(__file__).parent
spec=importlib.util.spec_from_file_location('frozen_evaluation_case',own/'p8_frozen_evaluation_dispatch.py')
module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
if __name__=='__main__':raise SystemExit(module.case_worker(own,Path(__file__)))
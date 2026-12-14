import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode=True
own=Path(__file__).parent
spec=importlib.util.spec_from_file_location('cohort_case_dispatch',own/'p8_local_cohort_dispatch.py')
module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
if __name__=='__main__':
    module.need(sys.argv[1:]==['--worker'],'explicit_case_worker')
    raise SystemExit(module.case_worker(own,Path(__file__)))

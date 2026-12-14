import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode=True
own=Path(r'C:\Projects\nmsdk-axone-control\p8-peer614-source-01')
spec=importlib.util.spec_from_file_location('frozen_dispatch614',own/'p8_frozen_evaluation_dispatch.py')
module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
if __name__=='__main__':raise SystemExit(module.main(own,614,'AQUA3060','qualify'))
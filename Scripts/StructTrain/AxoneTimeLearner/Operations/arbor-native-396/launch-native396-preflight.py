"""Only the non-model branch of the exact first-actual Native396 controller."""
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode = True
sys.argv = [str(Path(r'C:\Projects\nmsdk-axone-control\run-arbor-native396.py')), '--preflight']
runpy.run_path(sys.argv[0], run_name='__main__')

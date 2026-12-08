"""Enter the unchanged Native384 controller in its existing non-model mode."""
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode = True
entry = Path(r'C:\Projects\nmsdk-axone-control\run-arbor-native384.py')
sys.argv = [str(entry), '--preflight']
runpy.run_path(str(entry), run_name='__main__')

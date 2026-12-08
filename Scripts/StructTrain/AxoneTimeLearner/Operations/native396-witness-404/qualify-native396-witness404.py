"""Enter only the qualification branch of the exact eventual observer."""
from pathlib import Path
import runpy
import sys

entry=Path(r'C:\Projects\nmsdk-axone-control\observe-native396-404.py')
sys.argv=[str(entry),'--qualify']
runpy.run_path(str(entry),run_name='__main__')

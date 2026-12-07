from pathlib import Path
import sys,runpy
sys.dont_write_bytecode=True
runpy.run_path(str(Path(__file__).resolve().parent/'producer.py'),run_name='__main__')

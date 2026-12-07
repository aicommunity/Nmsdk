from pathlib import Path
import runpy,sys
path=Path('C:/Projects/TimeLearnerWorker/controls/elder-fixed-threshold8-a1/producer.py')
assert path.is_file()
sys.argv=[str(path),'launch']
runpy.run_path(str(path),run_name='__main__')

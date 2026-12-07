from pathlib import Path
import os,sys,json
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
os.execv(sys.executable,[sys.executable,'-B',str(Path(q['actor'])/'Scripts/StructTrain/TimeLearner/acceptance_primary.py'),str(C/'request.json')])

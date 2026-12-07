from pathlib import Path
import os,json
T=Path(os.environ['TEMP']).resolve();v=json.loads((T/'tl-finite20-current-12-20261203.json').read_bytes())['Jump12-inhibition-ClassicRs-Preinh-retained-recognition-20261203-r1'];t=v['terminal.json'];print(json.dumps(dict(unit=v['unit'],source_training_outcome=t['source_training_outcome'],Test=t['Test'],proposal=t['proposal'])))

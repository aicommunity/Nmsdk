from pathlib import Path
import json
c=Path('C:/Projects/TimeLearnerWorker/controls/terminal-search-summary9-proof-dj11');p=c/'tests.log';raw=p.read_bytes();print(json.dumps(dict(log=raw[-2500:].decode(errors='replace'))))
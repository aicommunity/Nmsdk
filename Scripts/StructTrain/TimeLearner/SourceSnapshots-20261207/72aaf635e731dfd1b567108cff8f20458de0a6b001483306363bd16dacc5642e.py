from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('D:/Projects/TimeLearnerWorker');N=B/'jobs/classic-nsgen-fourth-history-win8-20261130-fourth-560-reset';term=json.loads((N/'terminal.json').read_bytes());ev=json.loads((N/'native/evaluation.json').read_bytes());print(json.dumps(dict(terminal_keys=list(term),evaluation_keys=list(ev),trials_kind=type(term.get('trials')).__name__)))
'''
print(remote('Win8-fourth-terminal-schema','8',s,py='C:/Python313/python.exe'))

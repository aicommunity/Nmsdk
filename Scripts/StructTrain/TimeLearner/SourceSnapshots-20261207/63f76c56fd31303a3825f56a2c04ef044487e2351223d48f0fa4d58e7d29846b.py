from pathlib import Path
import base64,hashlib,json
p=Path('C:/Projects/TimeLearnerWorker/controls/Classic-cap24-after-cap8-audit-dx29/original-case/full-primary-audit.json');raw=p.read_bytes();assert len(raw)==96161 and hashlib.sha256(raw).hexdigest()=='80637368906aa15248893a3fb49ef1b51de3ee095285bd236cb4db3cbeec8036';print(json.dumps(dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())))

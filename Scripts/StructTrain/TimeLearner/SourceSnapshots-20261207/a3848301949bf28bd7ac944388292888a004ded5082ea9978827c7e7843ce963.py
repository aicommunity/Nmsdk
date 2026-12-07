from pathlib import Path
import json,os
P=Path('X:/Nmsdk-StructTrainExpArchive/experiments/2026-11-30')
for n in ['Jump12-GenNs-pair-original-Train-and-actual-Test-primary-20261130.json','Jump12-Pulse0d-SDK-and-actual-loaded-runtime-primary-20261130.json','Jump12-ClassicNs-pair-Soma-LT-report-20261130.json']:
 q=json.loads((P/n).read_bytes());print(n,json.dumps(q,ensure_ascii=False))

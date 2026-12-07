import json,os,datetime
from pathlib import Path
T=Path(os.environ['TEMP']);D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner')
r=json.loads((T/'tl-corrected-science-and-original-routing-12-20261204.json').read_bytes());p=D/'MatchedClassicRsLegacyFrozenResults-20261204.json';x=json.loads(p.read_bytes());x.update(nominal_source_routing_validity='invalid_nominal_tip_only_routing',actual_final_binding_audit=r);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf8')
r=json.loads((T/'tl-corrected-science-and-original-routing-17-20261204.json').read_bytes());p=D/'CorrectedClassicLegacyTrainLaunch-20261204.json';x=json.loads(p.read_bytes());x.update(execution='running_first_legacy_role',verified_UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),actual_parent=r['parent'],active_role='ClassicNsLegacy',owned_kernel=r['ClassicNsLegacy']['state'],all_processes_closed=False);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf8')
print('Verified live corrected Train and exact original Rs routing audit recorded.')

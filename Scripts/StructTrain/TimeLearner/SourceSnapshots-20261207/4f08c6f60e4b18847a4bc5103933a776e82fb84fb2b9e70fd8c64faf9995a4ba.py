from pathlib import Path
import os,json
T=Path(os.environ['TEMP'])
for ip in ['12','17']:
 r=json.loads(json.loads((T/f'tl-cycle-COn-source-and-projection-read-{ip}-20261130.json').read_bytes())['stdout']);a=r['source_audit'];c=a['composite_measurements'];print(ip,json.dumps(dict(package_keys=r['package_keys'],capacitance_keys=r['capacitance_keys'],configuration=r['configuration'],files=r['files'],source_audit_keys=list(a),composite_keys=list(c),counts=dict(groups=len(c['groups']),purposes={p:sum(g['purpose']==p for g in c['groups'])for p in set(g['purpose']for g in c['groups'])})))[:5200])

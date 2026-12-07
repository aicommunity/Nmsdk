from pathlib import Path
import os,json,collections
T=Path(os.environ['TEMP'])
for ip in ['12','17']:
 r=json.loads(json.loads((T/f'tl-cycle-COn-source-and-projection-read-{ip}-20261130.json').read_bytes())['stdout']);a=r['source_audit'];c=a['composite_measurements'];print(ip,'groups',collections.Counter((g['purpose'],g['capacitance']['revision_kind'])for g in c['groups']),'extra audit fields',list(a)[12:]);print('search',r['configuration']['search'])

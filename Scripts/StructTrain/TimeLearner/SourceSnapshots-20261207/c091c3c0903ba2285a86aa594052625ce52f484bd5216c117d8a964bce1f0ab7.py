from pathlib import Path
import os,json,collections
T=Path(os.environ['TEMP'])
for h in['11','17','12','4','8','14']:
 x=json.loads((T/('tl-consolidation-Git-'+h+'-20261206.json')).read_bytes());d=json.loads(x['stdout']);actual=[r for r in d['repositories']if r['repository']in('/home/user/Nmsdk','/home/user/tl-agent/Nmsdk','C:\\Projects\\Nmsdk','D:\\Projects\\Nmsdk')or any(r['repository'].replace('\\','/').endswith(v)for v in('/Nmsdk/Bin','/Nmsdk/Rdk','/Nmsdk/Libraries/Nmsdk-PulseLib'))]
 print(json.dumps(dict(host=h,errors=d['errors'][:3],canonical=[dict(path=r['repository'],origin=r['origin'],origin_error=r['origin_error'],branch=r['current_branch'],HEAD=r['HEAD'],heads=len(r['branches']),not_advertised=[b['name']for b in r['branches']if not b['tip_advertised_by_some_origin_branch']][:8])for r in actual[:8]]),ensure_ascii=False))

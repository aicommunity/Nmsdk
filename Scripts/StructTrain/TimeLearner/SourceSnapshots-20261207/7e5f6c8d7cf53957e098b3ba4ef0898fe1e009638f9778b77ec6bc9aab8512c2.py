from pathlib import Path
import json,os
r=json.loads((Path(os.environ['TEMP'])/'tl-cycle-Jump12-catalogue-layout4-20261130.json').read_bytes());v=json.loads(r['stdout']);b=v['catalogues'][0]['bundle_excerpt']['members'];print('\n'.join(k for k in b if k.startswith('source-7/') and(k.endswith('execution.json')or k.endswith('job.json')or k.endswith('run-manifest.json'))));print('SDK files\n'+'\n'.join(k for k in v['catalogues'][1]['bundle_excerpt']['members']if not k.startswith(('SDK-source/','analysis-source/','actual-runtime-files/'))))

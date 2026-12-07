from pathlib import Path
import os,json
s=json.loads((Path(os.environ['TEMP'])/'tl-ClassicNs-short16-closed-source-and-archive-admission-20261203.json').read_bytes())
for k in ['sdk_source','runtime','source_manifest','model','design_gate_request']:
 print(k,json.dumps(s['source_request'][k])[:850])
for c in s['terminal']['cases']:
 targets=[r for r in c['timing']['trials']if r['label']=='target'];print(c['case_id'],[r['spike_times_from_last_input']for r in targets])

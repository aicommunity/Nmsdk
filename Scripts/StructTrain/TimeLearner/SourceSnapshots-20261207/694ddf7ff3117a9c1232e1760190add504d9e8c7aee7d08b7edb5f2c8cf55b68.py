from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,collections
P=Path('C:/Projects/TimeLearnerWorker/jobs/classic-rs-traversal-matched-cold-pair-win14-20261130/round-robin/train/native/train_stopped_summary.json');s=json.loads(P.read_bytes());h=s['historical_summary'];rows=[]
for c in h['candidates']:rows.append(dict(input=c['input_index'],L=c['parameters']['length'],Rs=c['parameters']['resistance'],purpose=c['measurement_purpose'],epoch=c['model_epoch'],timing=[c['timing_low'],c['timing_high']],amplitude=c['amplitude_residual'],within=[c['within_timing'],c['within_amplitude']],fullL=[p['length']for p in c['full_parameters']]))
t=s['terminal_event'];print(json.dumps(dict(candidates=rows,terminal={k:v for k,v in t.items()if k not in ['selected_probe_packets','source_neuron_identity','source_capacitance_state','source_dataset_identity','native_transactions']})))
'''
v=remote('Win14-Rs-roundrobin-measured-candidates','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe');print(json.dumps(v)[:20500])

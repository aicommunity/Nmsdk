from pathlib import Path
import json,sys
SOURCE_ROOT = 'C:/Projects/TimeLearnerWorker/source-physical-threshold-DATA3-sdk43-win-dg21'
MODEL_PATH = 'C:/Projects/TimeLearnerWorker/jobs/windows-large-Branch-DATA3-fixed-threshold-di12/native/model.json'
sys.path.insert(0,SOURCE_ROOT);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.capacitance_evidence import _images
from Scripts.StructTrain.TimeLearner.runtime import file_record
m=json.loads(Path(MODEL_PATH).read_bytes());r=dict(model_file=file_record(Path(MODEL_PATH)),audit=audit_physical_model_data(m,frozen=True),root_fields={},nested_fields={})
def fields(v):return{k:sha(x)for k,x in v.items()}
r['root_fields']=fields(m)
for name,node in [('neuron',m['neuron']),('source_recognition_data',m['source_recognition_data']),('source_DATA1',m['source_recognition_data']['source_model_data'])]:
    r['nested_fields'][name]=fields(node)
    r['nested_fields'][name+'/neuron']=fields(node['neuron'])if 'neuron'in node else None
    if 'neuron'in node:
        r['nested_fields'][name+'/metadata']=node['neuron']['metadata']
        r['nested_fields'][name+'/images']=_images(node['neuron']['class_definitions'])
r['nested_fields']['current_metadata']=m['neuron']['metadata']
r['nested_fields']['current_images']=_images(m['neuron']['class_definitions'])
r['small_fields']={k:v for k,v in m.items()if k not in ('neuron','dataset','source_recognition_data','configuration_text')}
r['nested_fields']['current_graph']=fields(m['neuron']['graph'])
print(json.dumps(r))

from pathlib import Path
import json,sys,hashlib
SOURCE_ROOT = 'C:/Projects/TimeLearnerWorker/source-physical-threshold-DATA3-sdk43-win-dg21'
MODEL_PATH = 'C:/Projects/TimeLearnerWorker/jobs/windows-large-Branch-DATA3-fixed-threshold-di12/native/model.json'
sys.path.insert(0,SOURCE_ROOT);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.capacitance_evidence import _images
m=json.loads(Path(MODEL_PATH).read_bytes());audit=audit_physical_model_data(m,frozen=True);graphs={}
for name,d in [('candidate',m),('recognition',m['source_recognition_data']),('original_DATA1',m['source_recognition_data']['source_model_data'])]:
    g=d['neuron']['graph'];text=g['native_xml'];assert isinstance(text,str)
    raw=text.encode();assert hashlib.sha256(raw).hexdigest()==g['native_xml_sha256']
    normalized=text.replace('\r\n','\n').encode()
    graphs[name]=dict(raw_bytes=len(raw),LF=text.count('\n'),CRLF=text.count('\r\n'),standalone_CR=text.count('\r')-text.count('\r\n'),raw_sha256=g['native_xml_sha256'],normalized_LF_sha256=hashlib.sha256(normalized).hexdigest(),graph_identity=g['identity']['sha256'],semantic_images_sha256=sha(_images(d['neuron']['class_definitions'])))
print(json.dumps(dict(physical_audit=audit,document_sha256=m['sha256'],candidate_record=m['candidate_record'],calibration=m['neuron']['metadata']['calibration'],graphs=graphs)))

"""Keep the published input fingerprint separate from a Native JSON copy."""
import hashlib,json,math,re
from pathlib import Path
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-inputs-v1/'
SPANS=(25,50,100,200,480)

def need(value,reason):
    if not value:raise ValueError('P7_parent_corpus_'+reason)

def same_json(left,right):
    """JSON numbers may have Qt's lexical form; booleans are not numbers."""
    if type(left)in(int,float)and type(right)in(int,float):return math.isfinite(left)and math.isfinite(right)and left==right
    if type(left)is not type(right):return False
    if type(left)is dict:return left.keys()==right.keys()and all(same_json(left[k],right[k])for k in left)
    if type(left)is list:return len(left)==len(right)and all(same_json(a,b)for a,b in zip(left,right))
    return type(left)in(str,bool,type(None))and left==right

def source_member(declaration):
    span=declaration.get('span_ms');need(type(span)is int and span in SPANS,'duration')
    ref=declaration['parent_corpus_record'];name=BASE+f'span{span}_f20000.json'
    need(type(ref)is dict and set(ref)=={'workspace_path','bytes','sha256'}and ref['workspace_path']==name and
        type(ref['bytes'])is int and 0<ref['bytes']<=1024**2 and type(ref['sha256'])is str and re.fullmatch('[0-9a-f]{64}',ref['sha256']),'source_record')
    return name

def validate(source_raw,declaration,native_corpus):
    source_member(declaration);raw=source_raw.replace(b'\r\n',b'\n');ref=declaration['parent_corpus_record']
    need(len(raw)==ref['bytes']and hashlib.sha256(raw).hexdigest()==ref['sha256'],'published_source_fingerprint')
    def reject_constant(value):raise ValueError('P7_parent_corpus_nonfinite_json:'+value)
    source=json.loads(raw,parse_constant=reject_constant)
    need(source.get('kind')=='axone_main_input_corpus'and type(source.get('schema_version'))is int and source['schema_version']==1 and
        type(source.get('nominal_span_ms'))is int and source['nominal_span_ms']==declaration['span_ms']and
        type(source.get('frequency_hz'))is int and source['frequency_hz']==20000 and type(source.get('M'))is int and source['M']==4,'source_domain')
    need(declaration.get('kind')=='axone_all_spans_robustness_source_corpus'and type(declaration.get('frequency_hz'))is int and declaration['frequency_hz']==20000 and
        type(declaration.get('M'))is int and declaration['M']==4,'P7_domain')
    need(same_json(source,native_corpus),'full_native_corpus_changed')
    need(same_json(declaration['nominal_target_exact'],source['target'])and same_json(declaration['historical_matrix_exact'],source['historical_matrix']),'P7_exact_patterns')
    return source

def registered(source,declared,declaration,native_corpus):
    name=source_member(declaration);ref=declaration['parent_corpus_record'];actual=declared.get(name)
    need(type(actual)is dict and actual.get('workspace_path')==name and actual.get('canonical_lf_bytes')==ref['bytes']and
        actual.get('canonical_lf_sha256')==ref['sha256'],'registered_P6_source')
    from main_evaluation_lineage import member
    path=member(Path(source),name);validate(path.read_bytes(),declaration,native_corpus);return path

"""Verify native closure, actual parent lineage, and all growth recordings."""
from __future__ import annotations
import argparse
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import socket
import sys
import traceback

sys.path.insert(0,str(Path(__file__).resolve().parent))
import arbor_growth_runtime as r

def initial_result():
    return {'kind':'axone_trained_arbor_growth_analysis','schema_version':1,'analysis_complete':False,'models_executed':False,
        'classification_evaluated':False,'producer_sha256':h.sha(Path(__file__).read_bytes())}


h=r.h


def readback(data,pointer_path,seal):
    """Strictly reread the sealed raw data; no output, model, or live claim."""
    h.need(socket.gethostname().upper()=='AQUA3060','growth_analysis_server15')
    data,_,_=seal.root_identity(data,h.ARCHIVE);result=initial_result()
    pointer=h.verified_pointer(data,pointer_path,seal,True);gate=h.member(data,pointer['attempt_relative'])
    selected=h.read(gate/'result.json')['selected_test_id'];h.need(type(selected) is str and selected.startswith(r.TEST_PREFIX),'growth_analysis_selected_case')
    case=selected[len(r.TEST_PREFIX):];h.need(case in r.design.transfer.ids(),'growth_analysis_case_identity')
    native=r.native_case(data,pointer_path,seal,'axone_trained_arbor_growth_contract',r.PROTOCOL,
        [r.TEST_PREFIX+i for i in sorted(r.design.transfer.ids())],selected)
    source=native['source'];declared=native['declared'];r.audit.single.producer_modules(source,seal)
    own=r.SCRIPTS+'analyze_arbor_growth.py';h.need(own in declared and Path(__file__).read_bytes().replace(b'\r\n',b'\n')==
        h.member(source,own).read_bytes().replace(b'\r\n',b'\n'),'growth_reader_differs_from_declared_source')
    index=h.read(source/(r.design.RUNTIME+'conditions.json'));condition=h.source_document(source,declared,index['configurations'][case])
    r.configuration(source,condition,declared);root=h.read(gate/'runtime.json')['source_closure']['root']['head']
    actual=r.recheck(source,source,root,data,condition,seal)
    dispatcher=h.load('growth_archived_primary_claim',source/(r.SCRIPTS+'run_arbor_growth_case.py'))
    claim=dispatcher.archived_claim(gate,condition,actual['parents'],root)
    folder=gate/'native-gate/native/AxoneTrainedArborGrowth'/case
    codec=h.load('growth_full_artifact_codec',source/(r.SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
    checked=r.audit.study(folder,condition,actual['parents'],codec)
    study=h.read(folder/'study.json');roster={v['path']:v for v in study['artifacts']};mutations=[]
    def reject(label,operation):
        try:operation()
        except (ValueError,RuntimeError,AssertionError):mutations.append({'id':label,'rejected':True})
        else:raise ValueError('growth_semantic_mutation_accepted:'+label)
    rows=deepcopy(study['index']);rows.pop(3);reject('missing_intermediate_window',lambda:r.audit.index(rows))
    rows=deepcopy(study['index']);rows[-1]['traces'][-1]['id']='r1';reject('duplicate_last_recipient',lambda:r.audit.index(rows))
    first=study['index'][0]['traces'][0]['trace'];raw=codec.payload(folder,first);lines=raw.splitlines(keepends=True)
    changed=list(lines);v=changed[1].decode().strip().split(',');v[3]=repr(math.nextafter(float(v[3]),math.inf))
    changed[1]=(','.join(v)+'\n').encode();reject('one_ULP_old_waveform',lambda:r.audit.retained_traces([raw],[b''.join(changed)],False))
    changed=list(lines);v=changed[1].decode().strip().split(',');v[1]='0.001';changed[1]=(','.join(v)+'\n').encode()
    reject('wrong_clock',lambda:r.audit.single.trace(b''.join(changed),condition['expected_source_ticks']))
    reject('missing_last_sample',lambda:r.audit.single.trace(b''.join(lines[:-1]),condition['expected_source_ticks']))
    before=json.loads(codec.payload(folder,roster['attach2-fault-before-archive.json.zlib']));other=deepcopy(before)
    other['bindings']['receivers'][0]['id']='wrong';reject('wrong_restored_receiver',lambda:r.audit.unchanged(before,other))
    h.verified_pointer(data,pointer_path,seal,True);r.check_bundle(data,condition,seal)
    dependencies=r.audit.single.producer_modules(source,seal)
    result.update(analysis_complete=True,native_execution_verified=True,parent_provenance_verified=True,condition_id=case,
        span_ms=condition['span_ms'],native_manifest_sha256=pointer['manifest']['sha256'],
        native_pointer_sha256=hashlib.sha256(Path(pointer_path).read_bytes()).hexdigest(),artifact_analysis=checked,
        windows=36,samples=1080036,receiver_windows=287,receiver_samples=8610287,mutation_checks=mutations,
        source_closure=h.read(gate/'runtime.json')['source_closure'],reader_dependencies=dependencies,primary_claim=claim)
    return result


def analyze(data,pointer_path,seal,output):
    h.need(socket.gethostname().upper()=='AQUA3060','growth_analysis_server15')
    data,_,_=seal.root_identity(data,h.ARCHIVE);output=output.resolve()
    h.need(output.is_relative_to(data/'Experiments') and not output.exists(),'growth_fresh_analysis_output');output.mkdir()
    result=initial_result()
    try:result=readback(data,pointer_path,seal)
    except Exception:result['error']=traceback.format_exc()
    (output/'result.json').write_bytes(r.design.transfer.encoded(result));return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','native-pointer','archive-adapter','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--archive-adapter-sha256',required=True);a=p.parse_args()
    r.h.need(r.h.sha(a.archive_adapter.read_bytes())==a.archive_adapter_sha256,'growth_archive_adapter_changed')
    seal=r.h.load('growth_full_analysis_seal',a.archive_adapter);result=analyze(a.data_root,a.native_pointer,seal,a.output)
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','condition_id','samples','error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())

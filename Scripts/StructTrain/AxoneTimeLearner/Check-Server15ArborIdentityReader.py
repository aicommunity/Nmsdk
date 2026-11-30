"""Replay existing sealed semantic identities through the prepared attachment reader."""
import argparse
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import sys
import traceback


def load(path,name):
    ast.parse(path.read_bytes(),filename=str(path))
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def main():
    assert socket.gethostname().upper()=='AQUA3060'
    control=Path(r'C:\Projects\nmsdk-axone-control')
    data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
    output=control/'arbor-attachment-identity-reader-regression-01'
    assert not output.exists();output.mkdir()
    result={'kind':'arbor_attachment_identity_reader_preparation','schema_version':1,
        'completed':False,'new_model_executed':False,
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        adapter_path=control/'Seal-Server15Attempt-source-binding-v1.py'
        assert hashlib.sha256(adapter_path.read_bytes()).hexdigest()=='6fa8c63a6573d21e04c333fe29ac1402fa7dd9b82a6c1e56c90f6fb08b71a399'
        adapter=load(adapter_path,'arbor_identity_archive')
        pointer_path=data/'Seals/local-training-full-ea1789b8-01/pointer.archive.json'
        adapter.verify(argparse.Namespace(data_root=data,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
            verify_pointer=pointer_path,maximum_bytes=8*1024**3,maximum_files=20000))
        pointer=json.loads(pointer_path.read_bytes())
        assert pointer['status']['native_checks_passed'] is True
        assert pointer['manifest']['sha256']=='f59c943a1d9a06a86f98747e528463dc51f46d1782d34e19c84f26aa4c6b2972'
        path=data/pointer['attempt_relative']/'native-gate/native/AxoneNativeProbe/CapturesCompletePacketsAndMeasuredWavesWithoutRoutingOrOwnershipEdits/complete.json'
        raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()=='5407876193d7d4184d49c98b45e36964764b3601046a6daceb93c5f99ae41954'
        evidence=json.loads(raw)
        reader_path=control/'arbor_attachment_evidence-v1.py'
        reader=load(reader_path,'arbor_identity_reader')
        sdk=Path(r'C:\Projects\nmsdk-axone-sdks\ea1789b8')
        sys.path.insert(0,str(sdk))
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
        codec=sdk/'Scripts/StructTrain/TimeLearner/model_identity.py'
        identities=[];mutants=[]
        for key in ('tree_model_identity','receiver_model_identity'):
            identity=evidence[key];model=reader.check_identity(identity,canonical_model_sha256)
            identities.append({'key':key,'schema_version':identity['schema_version'],
                'nodes':len(model['nodes']),'sha256':identity['sha256']})
            for mutation in ('wrong_digest','invalid','schema_mismatch','wrong_kind','unsigned_node_edit'):
                value=copy.deepcopy(identity)
                if mutation=='wrong_digest':value['sha256']='0'*64
                elif mutation=='invalid':value['valid']=False
                elif mutation=='schema_mismatch':value['schema_version']=1
                elif mutation=='wrong_kind':value['kind']='other_identity'
                else:value['model']['nodes'][0]['__reader_mutation_control__']=True
                try:reader.check_identity(value,canonical_model_sha256)
                except RuntimeError as error:mutants.append({'identity':key,'mutation':mutation,'reason':str(error)})
                else:raise RuntimeError('identity_reader_accepted_mutant:'+key+':'+mutation)
        assert len(identities)==2 and len(mutants)==10
        result.update(completed=True,input_manifest_sha256=pointer['manifest']['sha256'],
            input_sha256=hashlib.sha256(raw).hexdigest(),reader_sha256=hashlib.sha256(reader_path.read_bytes()).hexdigest(),
            codec_sha256=hashlib.sha256(codec.read_bytes()).hexdigest(),identities=identities,mutants=mutants,
            limitations=['Existing M=2 identities were replayed; no attachment operation was executed.',
                'A valid semantic digest is not a physical profile or attachment-transaction audit.',
                'Attachment-result and new-terminal readers still require actual attachment outputs.'])
    except BaseException as error:
        result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'completed':result['completed'],'identities':len(result.get('identities',[])),
        'mutants':len(result.get('mutants',[])),'result_sha256':hashlib.sha256((output/'result.json').read_bytes()).hexdigest(),
        'error':result.get('error')}))
    return 0 if result['completed'] else 1


if __name__=='__main__':raise SystemExit(main())

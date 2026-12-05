"""Independently read two closed, sealed real peer CPP25 attempts on .15."""
import argparse,hashlib,importlib.util,json,socket,xml.etree.ElementTree as ET
from pathlib import Path
ROOT='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange')
def read(p):return json.loads(p.read_bytes())
def record(p):
    raw=p.read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    assert socket.gethostname().upper()=='AQUA3060' and not a.output.exists()
    spec=importlib.util.spec_from_file_location('bound_reader_seal',Path(__file__).with_name('Seal-Server15Attempt.py'))
    seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    reference=DATA/'NativeChecks/main-evaluation-admission-full-0af2f8e0-01/result.json'
    baseline=read(reference);assert baseline['native_checks_passed'] and baseline['expected_cases']==25
    protocol=Path(r'C:\Projects\nmsdk-axone-sdks\0af2f8e0\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols\P6-main-bound-admission-v1.json')
    assert record(protocol)['sha256']=='c459ee61b7c4dda0113bc98143f5ce4d7bd3020be6526ea73db0ec2988c819bd'
    expected=read(protocol)['expected_test_ids'];assert len(expected)==25
    rows=[]
    for node,tag in(('MINIPC','n08'),('RYZEN7-5825U','n14')):
        name='main-evaluation-admission-full-0af2f8e0-'+tag+'-01'
        pointer=DATA/'Seals'/name/'pointer.archive.json'
        seal.verify(argparse.Namespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=pointer,maximum_bytes=2**30,maximum_files=2000))
        attempt=DATA/'NativeChecks'/name;value=read(attempt/'result.json');process=read(attempt/'native-gate/process/result.json')
        assert value['native_checks_passed'] and value['expected_cases']==25 and value['execution_node']==node
        assert value['compiled_root_commit']==ROOT and not value['models_executed'] and not value['compiler_executed']
        assert not value['scientific_execution_authorized'] and value['runtime_fingerprint']==baseline['runtime_fingerprint']
        assert process['execution']=='completed' and process['validity']=='valid' and process['returncode']==0
        assert process['all_processes_closed'] and not process['descendants_terminated']
        assert process['runtime_provenance']=='loaded_files_captured' and process['cooperative_capture']=='completed'
        xml=attempt/'native-gate/native.xml';tree=ET.parse(xml)
        cases=list(tree.iter('testcase'));ids=[c.attrib['classname']+'.'+c.attrib['name']for c in cases]
        assert sorted(ids)==sorted(expected) and not list(tree.iter('failure')) and not list(tree.iter('skipped'))
        stage=EXCHANGE/'Workers'/node/'runtime-stage-0af2f8e0-02'
        staged=read(stage/'result.json');source=read(stage/'source-preparation/result.json')
        assert staged['finished'] and staged['complete'] and staged['compiled_root_commit']==ROOT
        assert staged['verified_runtime_files']==23 and staged['verified_runtime_bytes']==58098149
        assert source['root_commit']==ROOT and source['source_complete'] and source['finished'] and source['error'] is None
        assert source['share_access']['readable'] and source['share_access']['writable']
        rows.append(dict(execution_node=node,cpp_cases_passed=25,actual_job_closed_naturally=True,
            observed_module_files=process['observed_module_files'],runtime_fingerprint=value['runtime_fingerprint'],
            full_source_preparation=record(stage/'source-preparation/result.json'),runtime_stage=record(stage/'result.json'),
            evidence=[record(q)for q in(pointer,attempt/'result.json',attempt/'native-gate/process/result.json',xml)]))
    summary=dict(kind='axone_bound_peer_cpp25_independent_readback',complete=True,compiled_root_commit=ROOT,
        nodes=rows,models_executed=False,compiler_executed=False,training_repeated=False,
        runtime_fingerprint=baseline['runtime_fingerprint'],numerical_admission_complete=False,
        scientific_execution_authorized=False,reference=record(reference))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x')as stream:json.dump(summary,stream,indent=2);stream.write('\n')
    print('both_actual_cpp25_read_and_verified_no_scientific_admission')
if __name__=='__main__':main()

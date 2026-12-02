"""Bounded P7 reader tests and regression on two sealed historical windows."""
import argparse
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import struct
import sys
import tempfile
import traceback
import unittest
import zlib

DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
PROTOCOL='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-window-reader-source-v1.json'


def need(value,reason):
    if not value:raise ValueError(reason)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def framed(folder,raw):
    """Derived transport fixture; raw historical bytes are left unchanged."""
    path=folder/'trace.csv.qcf';stored_hash=hashlib.sha256();count=0
    with path.open('xb') as stream:
        def write(raw):stream.write(raw);stored_hash.update(raw)
        write(b'AXQCF001')
        for offset in range(0,len(raw),65536):
            block=raw[offset:offset+65536];compressed=struct.pack('>I',len(block))+zlib.compress(block)
            write(struct.pack('>I',len(compressed)));write(compressed);count+=1
    return {'path':path.name,'encoding':'qt-qcompress-frames-v1','frame_raw_limit':65536,'frame_count':count,
        'raw_bytes':len(raw),'raw_sha256':hashlib.sha256(raw).hexdigest(),
        'stored_bytes':path.stat().st_size,'stored_sha256':stored_hash.hexdigest()}


def legacy(source,artifacts,protocol):
    seal=load('reader_regression_sealer',source/(SCRIPTS+'Seal-Server15Attempt.py'))
    def member(relative):
        value=Path(relative);need(not value.is_absolute() and not value.drive and '..' not in value.parts,'P7_reader_regression_member')
        result=seal.private(DATA/value);need(result.is_relative_to(DATA),'P7_reader_regression_escape');return result
    def verify(reference):
        pointer=member(reference['archive_relative'])
        seal.verify(argparse.Namespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
            verify_pointer=pointer,maximum_bytes=4*1024**3,maximum_files=20000))
        document=json.loads(pointer.read_bytes())
        need(document['manifest']['sha256']==reference['manifest_sha256'],'P7_reader_regression_pointer_changed')
        return document,json.loads(member(document['manifest_relative']).read_bytes())
    analysis,analysis_manifest=verify(protocol['historical_analysis_pointer'])
    native,native_manifest=verify(protocol['historical_native_pointer'])
    need(native['status']['native_checks_passed'] is False,'P7_reader_regression_negative_parent_changed')
    def payload_path(pointer,manifest,name):
        path=member(pointer['attempt_relative']+'/'+name)
        need(seal.record(path)==manifest['files'][name],'P7_reader_regression_file_changed');return path
    case_id=protocol['historical_case_id']
    case=json.loads(payload_path(analysis,analysis_manifest,case_id+'.json').read_bytes())
    summary=json.loads(payload_path(analysis,analysis_manifest,'result.json').read_bytes())
    need(summary['analysis_complete'] is True and summary['classification_evaluated'] is False and
        summary['verified_complete_windows']==136 and case['complete_calibration'] is True and
        case['native_manifest_sha256']==native['manifest']['sha256'],'P7_reader_regression_actual_calibration_scope')
    relative='native-gate/native/AxoneAllSpansLocalM4Evaluation/'+case_id+'/'
    folder=member(native['attempt_relative']+'/'+relative)
    codec=load('reader_regression_canonical',source/(SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
    old=load('reader_regression_events',source/(SCRIPTS+'Analyze-Server15LongStreamReadout.py'))
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
    import robustness_window_reader as reader
    stored=payload_path(native,native_manifest,relative+'corpus.json.zlib').read_bytes()
    record={'path':'corpus.json.zlib','encoding':'qt-qcompress-zlib-v1','stored_bytes':len(stored),
        'stored_sha256':hashlib.sha256(stored).hexdigest(),'raw_bytes':int.from_bytes(stored[:4],'big'),
        'raw_sha256':case['corpus_sha256']}
    corpus=json.loads(codec.payload(folder,record))
    corpus_rows=[corpus['target'],*corpus['historical_matrix'],*corpus['calibration_foils']]
    results=[]
    for window_id in protocol['historical_windows']:
        matches=[r for r in case['window_records'] if r['id']==window_id];need(len(matches)==1,'P7_reader_regression_window_missing');row=matches[0]
        raw={}
        for key in ('trace','physical','observation'):
            r=row[key];path=payload_path(native,native_manifest,relative+r['path'])
            need(seal.record(path)=={'bytes':r['stored_bytes'],'sha256':r['stored_sha256']},'P7_reader_regression_record_changed')
            raw[key]=codec.payload(folder,r)
        observation=json.loads(raw['observation']);physical=json.loads(raw['physical'])
        expected=[r for r in corpus_rows if r['id']==row['corpus_id']]
        need(expected and all(all(r[k]==expected[0][k] for k in ('isi_s','expected_source_ticks','role')) for r in expected),
            'P7_reader_regression_conflicting_input');expected=expected[0]
        need(observation['complete'] is True and observation['valid'] is True and observation['frequency_hz']==20000 and
            observation['maximum_samples']==30001 and observation['pattern_isi']==expected['isi_s'], 'P7_reader_regression_observation')
        origin=round(observation['begin']*20000)
        need(abs(origin/20000-observation['begin'])<=1e-12 and abs(observation['end']-observation['begin']-1.5)<=1e-12,
            'P7_reader_regression_native_clock')
        window={'id':window_id,'clock_origin_tick':origin,'end_tick':origin+30000,'local_end_tick':30000,'maximum_samples':30001,
            'expected_local_source_ticks':expected['expected_source_ticks'],
            'expected_absolute_source_ticks':[origin+t for t in expected['expected_source_ticks']],'reset_before_window':True}
        fixture_lock={'identity':physical['identity'],'threshold':codec.snapshot_threshold(physical['receiver_model_identity'])}
        original=reader.audit_lines(io.StringIO(raw['trace'].decode('utf-8')),window,physical,fixture_lock,codec,canonical,old.EventAccumulator)
        destination=artifacts/'legacy'/window_id;destination.mkdir(parents=True,exist_ok=False)
        trace=framed(destination,raw['trace'])
        derived=reader.audit_framed(destination,trace,window,physical,fixture_lock,codec,canonical,old.EventAccumulator)
        need(original=={k:v for k,v in derived.items() if k!='artifact_verification'},'P7_reader_regression_transport_changed_observation')
        results.append({'id':window_id,'source_raw_sha256':row['trace']['raw_sha256'],'source_record':row['trace'],
            'derived_record':trace,'clock_origin_tick':origin,'unique_samples':original['samples'],
            'source_events':len(original['events']['source']),'observations_equal_before_and_after_framing':True,
            'fixture_lock_is_not_P6_classifier_admission':True})
    verify(protocol['historical_analysis_pointer']);verify(protocol['historical_native_pointer'])
    need(sum(r['unique_samples'] for r in results)==protocol['expected_unique_historical_samples'],'P7_reader_regression_sample_count')
    return {'unique_historical_windows':len(results),'unique_historical_samples':sum(r['unique_samples'] for r in results),
        'reader_passes':2*len(results),'windows':results,'historical_Native_checks_passed':False,
        'failed_native_accepted':False,'classification_evaluated':False,'new_model_calls':0}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--action',choices=('tests','legacy'),required=True)
    p.add_argument('--source-root',type=Path,required=True);p.add_argument('--artifact-root',type=Path,required=True)
    a=p.parse_args();source=a.source_root.resolve(strict=True);artifacts=a.artifact_root.resolve(strict=True)
    need(socket.gethostname().upper()=='AQUA3060' and source.is_relative_to(CONTROL) and artifacts.is_relative_to(DATA/'Reviews'), 'P7_reader_service_scope')
    sys.dont_write_bytecode=True;sys.path[:0]=[str(source),str(source/SCRIPTS)]
    result={'kind':'axone_robustness_window_reader_service_phase','action':a.action,'complete':False,'models_executed':False}
    try:
        protocol=json.loads((source/PROTOCOL).read_bytes());need(protocol['runtime_execution_allowed'] is False and
            protocol['model_execution_allowed'] is False and protocol['training_allowed'] is False,'P7_reader_protocol_no_models')
        if a.action=='tests':
            os.environ['AXONE_READER_SOURCE_ROOT']=str(source);temporary=artifacts/'temporary';temporary.mkdir();tempfile.tempdir=str(temporary)
            tests=load('P7_reader_tests',source/(SCRIPTS+'test_robustness_window_reader.py'))
            suite=unittest.defaultTestLoader.loadTestsFromModule(tests)
            with (artifacts/'unit-tests.log').open('x',encoding='utf-8') as log:
                tested=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
            result.update(tests_run=tested.testsRun,failures=len(tested.failures),errors=len(tested.errors),skipped=len(tested.skipped))
            need(tested.wasSuccessful() and tested.testsRun==protocol['expected_unit_tests'] and not tested.skipped,'P7_reader_unit_tests_failed')
        else:result['historical_regression']=legacy(source,artifacts,protocol)
        result['complete']=True
    except Exception:result['error']=traceback.format_exc()
    finally:
        try:
            cleanup=load('P7_reader_service_cleanup',source/(SCRIPTS+'framed_artifact_probe_worker.py'))
            result['owned_service_cleanup']=cleanup.close_owned_compiler_helpers(source,allow_msvc=False)
        except Exception:result['cleanup_error']=traceback.format_exc();result['complete']=False
    with (Path.cwd()/'phase-result.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps({k:result.get(k) for k in ('action','complete','tests_run','error','cleanup_error')}))
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(main())

"""Independently audit every ordinary-generator sample of the shared P4/P6 corpus."""
from __future__ import annotations
import argparse
import copy
import csv
import hashlib
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import socket
import sys
import traceback

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def module(path,digest,name):
    require(sha(path.read_bytes())==digest,'common_input_dependency_changed')
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value

def check_window(observation,expected,raw,frequency):
    require(observation['id']==expected['id'] and observation['role']==expected['role'] and
        observation['isi_s']==expected['isi_s'] and sha(raw)==observation['csv_sha256'],'common_input_window_lineage')
    begin=observation['begin'];end=expected['expected_source_ticks'][-1]+40
    require(math.isfinite(begin) and observation['samples']==end+1 and
        abs(observation['end']-begin-end/frequency)<=1e-10,'common_input_window_bounds')
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8'),newline=''))
    require(reader.fieldnames==['tick','time','source'],'common_input_source_columns')
    fronts=[];high=False;count=0
    for tick,row in enumerate(reader):
        require(set(row)=={'tick','time','source'} and row['tick']==str(tick),'common_input_nonconsecutive_tick')
        time=float(row['time']);value=float(row['source']);count+=1
        require(math.isfinite(time) and abs(time-begin-tick/frequency)<=1e-10 and value in (0.,1.),'common_input_clock_or_amplitude')
        if value==1. and not high:fronts.append(tick)
        high=value==1.
    require(count==end+1 and not high and fronts==expected['expected_source_ticks']==observation['actual_source_ticks'],
        'common_input_actual_front_mismatch_or_censoring')
    history=observation['actual_source_history'];require(len(history)==4,'common_input_history_missing')
    require(all(math.isfinite(t) and abs((t-begin)*frequency-tick)<=1e-6 for t,tick in zip(history,fronts)),
        'common_input_history_does_not_match_output_fronts')
    return count

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','gate-helper','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','gate-helper-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    adapter=module(args.archive_adapter,args.archive_adapter_sha256,'common_input_archive')
    helper=module(args.gate_helper,args.gate_helper_sha256,'common_input_gate_helper')
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_common_input_audit_required');output.mkdir(parents=True)
    result={'kind':'axone_common_input_corpus_analysis','schema_version':1,'analysis_complete':False,
        'model_executed':False,'scientific_verdict':None,'producer_sha256':sha(Path(__file__).read_bytes())}
    try:
        gate,contract,pointer=helper.native_gate(data,args.gate_pointer,14,adapter,args)
        require(contract['kind']=='axone_common_conditions_contract' and contract['protocol_id']=='P3-P6-common-conditions-v2',
            'common_input_native_contract_changed')
        runtime=read(gate/'runtime.json');source=Path(runtime['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        require(source_closure(source)==runtime['source_closure'],'common_input_sdk_changed')
        for record in contract['source_records']:
            raw=(source/record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
            require(len(raw)==record['canonical_lf_bytes'] and sha(raw)==record['canonical_lf_sha256'],'common_input_declared_source_changed')
        rows=[];controls=[];total_samples=0;first_control=True
        for span in (25,50,100,200,480):
            recipe_path=source/f'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/common-inputs-v1/span{span}_f20000.json'
            corpus=read(recipe_path);expected=corpus['historical_matrix']+corpus['calibration_foils']+corpus['independent_test_foils']
            require(len(expected)==280 and len({r['id'] for r in expected})==280 and corpus['frequency_hz']==20000 and
                len(corpus['historical_matrix'])==8 and len(corpus['calibration_foils'])==16 and len(corpus['independent_test_foils'])==256,
                'common_input_corpus_inventory')
            target=corpus['target']['expected_source_ticks'];excluded={tuple(r['expected_source_ticks']) for r in corpus['historical_matrix']}
            for r in corpus['calibration_foils']+corpus['independent_test_foils']:
                ticks=r['expected_source_ticks'];require(len(ticks)==4 and ticks[0]==target[0] and ticks[-1]==target[-1] and
                    all(type(t) is int for t in ticks) and all(b-a>=40 for a,b in zip(ticks,ticks[1:])) and tuple(ticks) not in excluded,
                    'common_input_new_corpus_duplicate_boundary_or_spacing')
                excluded.add(tuple(ticks))
            for policy in ('rewind','monotonic'):
                case=f'span{span}_{policy}';folder=gate/'native-gate/native/AxoneCommonInputs'/case
                report=read(folder/'source-readback.json');observations=report['presentations']
                require(report['kind']=='axone_common_input_source_observation' and report['complete'] is True and
                    report['corpus_id']==corpus['corpus_id'] and report['corpus_sha256']==sha(recipe_path.read_bytes()) and
                    report['source_class']=='NPulseGeneratorTransit' and report['frequency_hz']==20000 and
                    report['clock_policy']==('monotonic' if policy=='monotonic' else 'rewind_before_each_window') and
                    report['state_generation']==2 and report['logger_debug_enabled'] is True and
                    report['original_logger_system_mask']==4294967295 and report['logger_system_mask']==4294967291 and
                    report['training_performed'] is False and report['receiver_present'] is False and report['classification_evaluated'] is False,
                    'common_input_native_scope_changed')
                require(len(observations)==280 and {p.name for p in folder.iterdir()}=={'source-readback.json',*[r['id']+'.csv' for r in expected]},
                    'common_input_primary_inventory')
                previous_end=None;samples=0
                for observation,wanted in zip(observations,expected):
                    raw=(folder/(wanted['id']+'.csv')).read_bytes();samples+=check_window(observation,wanted,raw,20000)
                    begin=observation['begin']
                    require((policy=='rewind' and begin==0.) or (policy=='monotonic' and
                        ((previous_end is None and begin==0.) or (previous_end is not None and abs(begin-previous_end-1/20000)<=1e-10))),
                        'common_input_reset_clock_policy_changed')
                    previous_end=observation['end']
                    if first_control:
                        for name,edit in (
                            ('false_first_front',lambda o:o['actual_source_ticks'].__setitem__(0,o['actual_source_ticks'][0]+1)),
                            ('missing_sample',lambda o:o.__setitem__('samples',o['samples']-1)),
                            ('false_history',lambda o:o['actual_source_history'].__setitem__(1,o['actual_source_history'][1]+1/20000))):
                            changed=copy.deepcopy(observation);edit(changed)
                            try:check_window(changed,wanted,raw,20000)
                            except RuntimeError as error:controls.append({'name':name,'rejected':True,'reason':str(error)})
                            else:raise RuntimeError('common_input_mutation_not_rejected:'+name)
                        first_control=False
                rows.append({'case':case,'windows':280,'samples':samples,'corpus_sha256':report['corpus_sha256'],
                    'actual_fronts_and_histories_checked':True,'all_source_csv_samples_checked':True})
                total_samples+=samples
        require(source_closure(source)==runtime['source_closure'],'common_input_audit_changed_sdk')
        result.update(analysis_complete=True,input_manifest_sha256=pointer['manifest']['sha256'],rows=rows,
            windows=2800,new_independent_foils=1280,new_calibration_foils=80,total_actual_samples=total_samples,mutation_controls=controls,
            scope='Actual ordinary-generator source readback on both clock policies. No receiver, training, calibration response or classification outcome.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'windows':result.get('windows'),
        'actual_samples':result.get('total_actual_samples'),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())

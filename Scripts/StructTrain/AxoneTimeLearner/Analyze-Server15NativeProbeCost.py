"""Audit paired native cost records and exact accepted-pilot signal equivalence."""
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
import statistics
import sys
import traceback
import xml.etree.ElementTree as ET

def require(value,reason):
    if not value:raise RuntimeError(reason)

def read(path):return json.loads(path.read_bytes())
def sha_bytes(value):return hashlib.sha256(value).hexdigest()
def sha(path):return sha_bytes(path.read_bytes())

def module(path,expected):
    require(sha(path)==expected,'cost_archive_adapter_changed')
    spec=importlib.util.spec_from_file_location('cost_archive',path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value

def native_gate(data,pointer,count,adapter,args):
    adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer,
        maximum_bytes=8*1024**3,maximum_files=20000))
    document=read(pointer);status=document['status'];evidence=status.get('process_evidence',{})
    require(status['role']=='native' and status['complete'] is True and status['native_checks_passed'] is True and
        status['validity']=='valid' and status['process_closure']=='bound_windows_job_closed' and
        evidence.get('runtime_provenance')=='loaded_files_captured' and evidence.get('cooperative_capture')=='completed',
        'closed_captured_cost_or_reference_gate_required')
    gate=data/document['attempt_relative'];result=read(gate/'result.json');contract=read(gate/'source-protocol.json')
    require(result['complete'] is True and result['native_checks_passed'] is True and result['expected_cases']==count,
        'complete_cost_or_reference_inventory_required')
    ids=[]
    for item in ET.parse(gate/'native-gate/native.xml').iter('testcase'):
        require(item.get('status')=='run' and item.get('result')=='completed' and not list(item.iter('failure')) and
            not list(item.iter('skipped')),'cost_native_case_not_passed')
        ids.append(item.attrib['classname']+'.'+item.attrib['name'])
    require(len(ids)==count and set(ids)==set(contract['expected_test_ids']),'cost_xml_inventory_mismatch')
    return gate,contract,document

FIELDS='tick,time,source,path1,path2,path3,path4,soma1,soma2,soma3,soma4,lt_input,neuron_output'.split(',')
COUNTERS=('checks','context_ns','tree_revision_ns','receiver_revision_ns','pattern_ns',
          'tree_full_reads','tree_cache_hits','receiver_full_reads','receiver_cache_hits')
WALL=('reset_ns','begin_ns','calculate_ns','observe_ns','finish_ns')

def integer(value):
    require(type(value) is str and value.isascii() and value.isdecimal() and (value=='0' or not value.startswith('0')),
        'cost_exact_nonnegative_decimal_required')
    return int(value)

def fronts(rows,name):
    require(all(row[name] in (0.,1.) for row in rows),'cost_nonbinary_source_or_terminal')
    require(rows[0][name]==rows[-1][name]==0.,'cost_censored_source_or_terminal')
    return [i for i,row in enumerate(rows) if row[name]==1. and (i==0 or rows[i-1][name]==0.)]

def check_payload(report,csvs,reference,*,logging_contrast=False):
    require(type(logging_contrast) is bool,'declared_cost_comparison_required')
    require(report['kind']==('axone_calculation_logging_cost_observation' if logging_contrast else 'axone_probe_cost_observation') and report['schema_version']==1 and
        report['frequency_hz']==20000 and report['last_tick']==3000 and report['all_samples_identical'] is True and
        report['training_performed'] is False and report['physical_identity_unchanged'] is True,'cost_scope_or_native_claim_changed')
    runs=report['runs'];require(len(runs)==6 and set(csvs)=={f'run{i}' for i in range(6)},'cost_six_window_inventory_required')
    summaries=[]
    for i,run in enumerate(runs):
        key=f'run{i}';raw=csvs[key];timed=logging_contrast or i%2==1
        require(run['id']==key and run['pair']==i//2 and run['timers_enabled'] is timed and run['samples']==3001,
            'cost_pair_order_or_sample_count_changed')
        if logging_contrast:
            require(report['logging_contrast'] is True and report['original_logger_system_mask']==4294967295 and
                report['excluded_logger_system_mask']==4 and run['logger_debug_enabled'] is True and
                run['property_dump_enabled'] is (i%2==0) and run['logger_system_mask']==(4294967295 if i%2==0 else 4294967291),
                'cost_logging_change_must_only_remove_property_dump_bit')
        require(run['csv_sha256']==sha_bytes(raw) and raw==reference,'cost_raw_not_exact_accepted_pilot_prefix')
        reader=csv.DictReader(io.StringIO(raw.decode('utf-8'),newline=''))
        require(reader.fieldnames==FIELDS,'cost_raw_header_changed');rows=[]
        for tick,item in enumerate(reader):
            require(set(item)==set(FIELDS) and item['tick']==str(tick),'cost_raw_nonconsecutive_tick')
            values={k:float(v) for k,v in item.items()}
            require(all(math.isfinite(v) for v in values.values()) and abs(values['time']-tick/20000.)<=1e-12,
                'cost_raw_clock_or_nonfinite_value')
            rows.append(values)
        require(len(rows)==3001,'cost_raw_window_incomplete')
        source_ticks=fronts(rows,'source')
        require(source_ticks==run['source_ticks']==[11,94,261,511],'cost_actual_input_changed')
        terminal_ticks={name:fronts(rows,name) for name in FIELDS[3:7]}
        require(all(len(value)==4 for value in terminal_ticks.values()),'cost_terminal_packet_not_complete')
        count={name:integer(run[name]) for name in COUNTERS};wall={name:integer(run[name]) for name in WALL}
        require(all(value>0 for value in wall.values()),'cost_phase_timer_not_positive')
        if timed:
            require(count['checks']==3002 and all(count[name]>0 for name in COUNTERS[1:5]),'cost_check_sections_not_measured')
            for owner in ('tree','receiver'):
                require(count[owner+'_full_reads']>=2 and count[owner+'_full_reads']+count[owner+'_cache_hits']==3003,
                    'cost_observer_read_inventory_changed')
            require(sum(count[name] for name in COUNTERS[1:5])<=wall['observe_ns']+wall['finish_ns'],
                'cost_nested_measurements_exceed_external_phases')
        else:require(all(value==0 for value in count.values()),'cost_disabled_timer_has_measurements')
        summaries.append({'id':key,'timers_enabled':timed,'phase_ms':{k:v/1e6 for k,v in wall.items()},
            'check_ms':{k:count[k]/1e6 for k in COUNTERS[1:5]},'counters':count,
            'source_ticks':source_ticks,'terminal_ticks':terminal_ticks,'raw_sha256':sha_bytes(raw)})
        if logging_contrast:summaries[-1].update(property_dump_enabled=run['property_dump_enabled'],logger_system_mask=run['logger_system_mask'])
    return summaries

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','reference-pointer','archive-adapter','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256'):parser.add_argument('--'+name,required=True)
    parser.add_argument('--logging-regression',action='store_true')
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    adapter=module(args.archive_adapter,args.archive_adapter_sha256);data,_,_=adapter.root_identity(args.data_root,args.archive_id)
    output=args.output.resolve();require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_cost_analysis_required')
    output.mkdir(parents=True)
    result={'kind':'axone_native_probe_cost_analysis','schema_version':1,'analysis_complete':False,
        'scientific_verdict':None,'model_executed':False,'producer_sha256':sha(Path(__file__))}
    try:
        gate,contract,pointer=native_gate(data,args.gate_pointer,14 if args.logging_regression else 13,adapter,args)
        reference,reference_contract,reference_pointer=native_gate(data,args.reference_pointer,6,adapter,args)
        require(((args.logging_regression and contract['kind']=='axone_native_probe_cost_logging_contract' and contract['protocol_id'] in ('P2-native-probe-cost-v4','P2-native-probe-cost-v5')) or
            (not args.logging_regression and contract['kind']=='axone_native_probe_cost_contract' and contract['protocol_id'] in ('P2-native-probe-cost-v1','P2-native-probe-cost-v2','P2-native-probe-cost-v3'))) and
            reference_contract['kind']=='axone_managed_m4_pilot_contract' and
            reference_pointer['attempt_relative']=='NativeChecks/managed-m4-pilot-full-ec479435-01','cost_declared_reference_changed')
        runtime=read(gate/'runtime.json');source=Path(runtime['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        require(source_closure(source)==runtime['source_closure'],'cost_sdk_changed')
        for record in contract['source_records']:
            raw=(source/record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
            require(len(raw)==record['canonical_lf_bytes'] and sha_bytes(raw)==record['canonical_lf_sha256'],'cost_declared_source_changed')
        folder=gate/'native-gate/native/AxoneManagedPilot/probe_cost'
        require({p.name for p in folder.iterdir()}=={'initial-identity.json','cost.json',*[f'run{i}.csv' for i in range(6)]},
            'cost_primary_inventory_changed')
        pilot=reference/'native-gate/native/AxoneManagedPilot/span25_c25pf'
        accepted_raw=(pilot/'probe0.csv').read_bytes();reference_bytes=b''.join(accepted_raw.splitlines(keepends=True)[:3002])
        require(len(reference_bytes.splitlines())==3002,'cost_reference_prefix_incomplete')
        initial=read(folder/'initial-identity.json');prior=read(pilot/'probe0.json')['identity']
        for name in ('kind','schema_version','source','frequency_hz','root_order','paths'):
            require(initial[name]==prior[name],'cost_initial_source_or_layout_differs_from_pilot')
        report=read(folder/'cost.json');csvs={f'run{i}':(folder/f'run{i}.csv').read_bytes() for i in range(6)}
        rows=check_payload(report,csvs,reference_bytes);mutations=[]
        for label,change in (
            ('false_source_front',lambda value:value['runs'][0]['source_ticks'].__setitem__(0,12)),
            ('missing_revision_reads',lambda value:value['runs'][1].__setitem__('tree_full_reads','0')),
            ('wrong_disabled_setting',lambda value:value['runs'][0].__setitem__('timers_enabled',True)),
            ('false_primary_digest',lambda value:value['runs'][1].__setitem__('csv_sha256','0'*64))):
            changed=copy.deepcopy(report);change(changed)
            try:check_payload(changed,csvs,reference_bytes)
            except RuntimeError as error:mutations.append({'name':label,'rejected':True,'reason':str(error)})
            else:raise RuntimeError('cost_mutation_not_rejected:'+label)
        paired=[]
        for pair in range(3):
            disabled,enabled=rows[2*pair:2*pair+2]
            paired.append({'pair':pair,'observe_ratio_enabled_over_disabled':
                enabled['phase_ms']['observe_ns']/disabled['phase_ms']['observe_ns']})
        if args.logging_regression:
            folder=gate/'native-gate/native/AxoneManagedPilot/calculate_logging_cost'
            require({p.name for p in folder.iterdir()}=={'initial-identity.json','cost.json',*[f'run{i}.csv' for i in range(6)]},
                'logging_regression_primary_inventory_changed')
            logging_initial=read(folder/'initial-identity.json')
            # Each fixture registers private images with its own suite prefix.
            # Do not equate their class names or whole-graph identity hashes.
            for name in ('kind','schema_version','source','frequency_hz','root_order','paths'):
                require(logging_initial[name]==initial[name],'logging_regression_initial_source_or_layout_changed')
            logging_report=read(folder/'cost.json');logging_csvs={f'run{i}':(folder/f'run{i}.csv').read_bytes() for i in range(6)}
            logging_rows=check_payload(logging_report,logging_csvs,reference_bytes,logging_contrast=True)
            for label,change in (
                ('foreign_logger_mask',lambda value:value['runs'][1].__setitem__('logger_system_mask',0)),
                ('missing_guard_call',lambda value:value['runs'][1].__setitem__('checks','3001')),
                ('disabled_logging_timer',lambda value:value['runs'][1].__setitem__('timers_enabled',False)),
                ('missing_tree_read',lambda value:value['runs'][1].__setitem__('tree_full_reads','0'))):
                changed=copy.deepcopy(logging_report);change(changed)
                try:check_payload(changed,logging_csvs,reference_bytes,logging_contrast=True)
                except RuntimeError as error:mutations.append({'name':label,'rejected':True,'reason':str(error)})
                else:raise RuntimeError('logging_regression_mutation_not_rejected:'+label)
            result.update(logging_rows=logging_rows,all_twelve_full_windows_equal_to_accepted_prefix=True,
                clean_sdk_logging_regression=True)
        require(source_closure(source)==runtime['source_closure'],'cost_analysis_changed_sdk')
        result.update(analysis_complete=True,rows=rows,pairs=paired,mutation_controls=mutations,
            input_manifest_sha256=pointer['manifest']['sha256'],reference_manifest_sha256=reference_pointer['manifest']['sha256'],
            accepted_prefix_sha256=sha_bytes(reference_bytes),all_six_full_windows_equal_to_accepted_prefix=True,
            median_observe_ratio=statistics.median(p['observe_ratio_enabled_over_disabled'] for p in paired),
            scope='Measured wall-clock costs of the unchanged strict physical observer; no optimized implementation, training or classification claim.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'windows':len(result.get('rows',[])),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())

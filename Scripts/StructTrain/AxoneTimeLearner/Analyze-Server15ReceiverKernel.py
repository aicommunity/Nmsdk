"""Derive the common short-receiver reference and declared timing tolerance from every native sample."""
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
    require(sha(path.read_bytes())==digest,'receiver_kernel_dependency_changed')
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def close(a,b):return math.isfinite(a) and math.isfinite(b) and abs(a-b)<=1e-12*max(1.,abs(a),abs(b))

def measured_feature(rows,key):
    baseline=rows[0][key];maximum=max(r[key] for r in rows)
    first=next(i for i,r in enumerate(rows) if r[key]==maximum)
    last=first
    while last+1<len(rows) and rows[last+1][key]==maximum:last+=1
    require(0<first<=last<len(rows)-1 and maximum>baseline,'receiver_kernel_missing_interior_peak')
    half=(baseline+maximum)/2;left=first;right=last
    while left and rows[left-1][key]>=half:left-=1
    while right+1<len(rows) and rows[right+1][key]>=half:right+=1
    require(left>0 and right<len(rows)-1,'receiver_kernel_missing_half_width_boundary')
    crossings=[]
    for a,b in ((left-1,left),(right,right+1)):
        low,high=rows[a],rows[b];require(low[key]!=high[key],'receiver_kernel_flat_half_crossing')
        crossings.append(low['time']+(half-low[key])/(high[key]-low[key])*(high['time']-low['time']))
    width=crossings[1]-crossings[0]
    require(math.isfinite(width) and width>0.,'receiver_kernel_nonpositive_width')
    return {'baseline':baseline,'peak_amplitude':maximum-baseline,'raw_peak':maximum,'peak_time':rows[first]['time'],
        'plateau_end':rows[last]['time'],'half_height':half,'half_rise':crossings[0],'half_fall':crossings[1],
        'fwhm_s':width,'suggested_sync_tolerance_s':max(.0001,.05*width)}

def check_record(report,raw,branch,capacity,canonical):
    count=1 if branch else 4
    require(report['kind']=='axone_receiver_kernel_observation' and report['schema_version']==1 and report['complete'] is True and
        report['branch'] is branch and report['receiver_capacity_f']==capacity and report['frequency_hz']==20000 and
        report['samples']==8001 and report['source_onset_tick']==200 and report['source_isi_s']==[.01] and
        report['source_pulse_width_s']==.001 and report['somas']==count and report['short_attachment']==1 and
        report['initial_threshold']==1. and report['csv_sha256']==sha(raw) and report['logger_system_mask']==4294967291 and
        report['logger_debug_enabled'] is True and report['training_performed'] is False and report['axon_present'] is False and
        report['classification_evaluated'] is False,'receiver_kernel_native_scope_changed')
    identity=report['model_identity'];require(identity['valid'] is True and identity['diagnostics']==[] and
        identity['sha256']==canonical(identity['model']),'receiver_kernel_invalid_typed_model')
    require(report['checked_dynamic_source_controls']==['$.DatasetMatrix.Generator1.Frequency','$.DatasetMatrix.Generator1.Delay'],
        'receiver_kernel_dynamic_control_scope_changed')
    for value in (identity,report['model_identity_after']):
        require(value['valid'] is True and value['diagnostics']==[] and value['sha256']==canonical(value['model']),
            'receiver_kernel_invalid_final_identity')
        fixed=copy.deepcopy(value['model']);sources=0
        for node in fixed['nodes']:
            if node['path']=='$.DatasetMatrix.Generator1':
                for name in ('Frequency','Delay'):
                    require(name in node['parameters'],'receiver_kernel_missing_native_control');del node['parameters'][name]
                sources+=1
        require(sources==1 and canonical(fixed)==report['fixed_model_sha256'],'receiver_kernel_fixed_physics_changed')
    readback=report['membrane_readback'];require(len(readback)==2*count,'receiver_kernel_readback_inventory')
    require({r['path'] for r in readback}=={p for i in range(1,count+1) for p in (f'Soma{i}',f'Dendrite{i}_1')},
        'receiver_kernel_short_paths_changed')
    for membrane in readback:
        require(membrane['exc_capacity_f']==membrane['inh_capacity_f']==capacity and membrane['exc_resistance_ohm']==
            membrane['exc_resting_resistance_ohm']==1e7 and membrane['inh_resistance_ohm']==membrane['inh_resting_resistance_ohm']==1e8 and
            membrane['feedback_gain']==2. and all(math.isfinite(membrane[k]) for k in ('exc_fb_resistance_ohm','inh_fb_resistance_ohm')),
            'receiver_kernel_declared_channel_parameters_changed')
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8'),newline=''))
    fields=['tick','time','source',*[f'soma{i}' for i in range(1,count+1)],'lt_input','lt_decision','lt_output','neuron_output']
    require(reader.fieldnames==fields,'receiver_kernel_columns_changed');rows=[];fronts=[];high=False
    for tick,item in enumerate(reader):
        require(set(item)==set(fields) and item['tick']==str(tick),'receiver_kernel_nonconsecutive_tick')
        row={k:float(v) for k,v in item.items()};require(all(math.isfinite(v) for v in row.values()) and
            abs(row['time']-tick/20000)<=1e-12 and row['source'] in (0.,1.) and
            row['lt_output']==row['neuron_output']==0.,'receiver_kernel_clock_signal_or_spike_changed')
        if row['source']==1. and not high:fronts.append(tick)
        high=row['source']==1.;rows.append(row)
    require(len(rows)==8001 and fronts==[200] and not high,'receiver_kernel_source_or_window_changed')
    require(all(all(abs(r[f'soma{i}']-r['soma1'])<=1e-12 for i in range(2,count+1)) for r in rows),
        'receiver_kernel_nonuniform_control_somas')
    measured=[measured_feature(rows,f'soma{i}') for i in range(1,count+1)]
    require(len(report['soma_features'])==count,'receiver_kernel_feature_inventory')
    for actual,declared in zip(measured,report['soma_features']):
        require(all(close(v,declared[k]) for k,v in actual.items()),'receiver_kernel_soma_features_do_not_match_samples')
    decision=measured_feature(rows,'lt_decision')
    require(all(close(v,report['lt_features'][k]) for k,v in decision.items()),'receiver_kernel_lt_features_do_not_match_samples')
    return {'id':report['id'],'branch':branch,'capacity_f':capacity,'somas':count,'primary_csv_sha256':sha(raw),
        'model_sha256':identity['sha256'],'soma':measured[0],'lt':decision,'all_actual_samples_checked':True}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','gate-helper','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','gate-helper-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    adapter=module(args.archive_adapter,args.archive_adapter_sha256,'receiver_kernel_archive')
    helper=module(args.gate_helper,args.gate_helper_sha256,'receiver_kernel_gate_helper')
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_receiver_kernel_audit_required');output.mkdir(parents=True)
    result={'kind':'axone_receiver_kernel_analysis','schema_version':1,'analysis_complete':False,
        'model_executed':False,'scientific_verdict':None,'producer_sha256':sha(Path(__file__).read_bytes())}
    try:
        gate,contract,pointer=helper.native_gate(data,args.gate_pointer,14,adapter,args)
        require(contract['kind']=='axone_common_conditions_contract' and contract['protocol_id']=='P3-P6-common-conditions-v2',
            'receiver_kernel_native_contract_changed')
        runtime=read(gate/'runtime.json');source=Path(runtime['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
        require(source_closure(source)==runtime['source_closure'],'receiver_kernel_sdk_changed')
        for record in contract['source_records']:
            raw=(source/record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
            require(len(raw)==record['canonical_lf_bytes'] and sha(raw)==record['canonical_lf_sha256'],'receiver_kernel_declared_source_changed')
        checked=[];controls=[]
        for branch in (False,True):
            for capacity,suffix in ((1e-9,'c1000pf'),(25e-12,'c25pf')):
                case=('branch_' if branch else 'independent_')+suffix;folder=gate/'native-gate/native/AxoneReceiverKernel'/case
                require({p.name for p in folder.iterdir()}=={'kernel.json','single-pulse.csv','receiver-archive.json'},'receiver_kernel_primary_inventory')
                report=read(folder/'kernel.json');raw=(folder/'single-pulse.csv').read_bytes()
                checked.append(check_record(report,raw,branch,capacity,canonical_model_sha256))
                archive=read(folder/'receiver-archive.json');unsigned=dict(archive);archive_digest=unsigned.pop('sha256')
                require(report['receiver_archive_sha256']==sha((folder/'receiver-archive.json').read_bytes()) and
                    archive_digest==canonical_model_sha256(unsigned) and
                    archive['metadata']['implementation_id']=='axone-common-receiver-kernel-v1' and
                    archive['metadata']['state_kind']=='model_spec' and archive['metadata']['training']=={'status':'not_trained'} and
                    report['receiver_archive_model_sha256']==archive['graph']['identity']['sha256'],
                    'receiver_kernel_archive_lineage_changed')
                checked[-1].update(receiver_neuron_class=report['receiver_neuron_class'],receiver_archive_sha256=report['receiver_archive_sha256'])
                if not controls:
                    for name,change in (
                        ('changed_width',lambda r:r['soma_features'][0].__setitem__('fwhm_s',r['soma_features'][0]['fwhm_s']+.001)),
                        ('changed_tolerance',lambda r:r['soma_features'][0].__setitem__('suggested_sync_tolerance_s',.02)),
                        ('changed_capacity',lambda r:r['membrane_readback'][0].__setitem__('exc_capacity_f',2e-9))):
                        bad=copy.deepcopy(report);change(bad)
                        try:check_record(bad,raw,branch,capacity,canonical_model_sha256)
                        except RuntimeError as error:controls.append({'name':name,'rejected':True,'reason':str(error)})
                        else:raise RuntimeError('receiver_kernel_mutation_not_rejected:'+name)
        require(source_closure(source)==runtime['source_closure'],'receiver_kernel_audit_changed_sdk')
        result.update(analysis_complete=True,input_manifest_sha256=pointer['manifest']['sha256'],rows=checked,mutation_controls=controls,
            rule='max(2dt,0.05*measured_soma_FWHM)',reference_only=True,training_performed=False,
            scope='Four common short-path reference recordings before any delay search. Does not complete P3 carrier comparison or P4 training.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'conditions':len(result.get('rows',[])),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())

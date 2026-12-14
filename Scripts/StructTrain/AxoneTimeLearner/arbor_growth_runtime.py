"""Bind growth cases only to closed P5/P8 data; never execute a neuronal model."""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import re
import socket
import subprocess
import xml.etree.ElementTree as ET
import trained_arbor_growth as design
import arbor_transfer_runtime as t
import arbor_growth_audit as audit
from main_capacity import DiskCapacity,record
from main_execution_budget import GIB,validate_limits

h=t.h;e=t.e;BASE=design.BASE;SCRIPTS=design.SCRIPTS
KIND='axone_trained_arbor_growth_condition';PROTOCOL='P8-trained-arbor-growth-v1'
TEST_PREFIX='P8TrainedGrowth/AxoneTrainedArborGrowth.RetainsEveryOldTraceAcrossActualPreparedAttachmentsAndRollback/'
FOUNDATIONS=design.FOUNDATIONS
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
CLAIMS=CONTROL/'trained-arbor-growth-claims-v1'
CAPACITY_BYTES=512*GIB
OWN=[SCRIPTS+n for n in ('arbor_growth_runtime.py','analyze_arbor_growth.py','test_arbor_growth_runtime.py')]
OWN+=['Docs/StructTrain/AxoneTimeLearner/TrainedArborGrowthRuntimeProtocol.ru.md']
OWN+=[SCRIPTS+'run_arbor_growth_case.py',SCRIPTS+'test_arbor_growth_dispatch.py',
      'Docs/StructTrain/AxoneTimeLearner/TrainedArborGrowthDispatchProtocol-20261203.ru.md']
OWN+=[SCRIPTS+'run_arbor_growth_matrix.py',SCRIPTS+'test_arbor_growth_matrix.py',
      'Docs/StructTrain/AxoneTimeLearner/TrainedArborGrowthMatrixProtocol-20261203.ru.md']

def limits():
    return {'maximum_wall_seconds':14400,'maximum_memory_bytes':8*GIB,'maximum_primary_bytes':8*GIB,
        'maximum_log_bytes':64*1024**2,'minimum_free_bytes':64*GIB,'guard_poll_seconds':1.,
        'maximum_windows':36,'maximum_samples':1080036,'maximum_receiver_windows':287,'maximum_receiver_samples':8610287,
        'forecast_is_measurement_of_current_condition':False,'primary_limit_semantics':'sampled_stop_threshold_not_atomic_byte_ceiling'}

def dispatch_limits():
    return dict(t.dispatch_limits(),analysis_job_memory_bytes=8*GIB,analysis_job_wall_seconds=14400)

def foundation_tests(source):
    previous=design.transfer.read(source/design.transfer.PREVIOUS)
    tests=previous['expected_test_ids']+['AxoneArborBindingCheck.'+n for n in design.transfer.BINDING_TESTS]+[
        'AxoneArborGrowthPlan.'+n for n in design.PLAN_TESTS]
    h.need(len(tests)==len(set(tests))==120,'growth_exact_foundation_inventory');return tests

def complete_transfer_pairs(rows):
    h.need(type(rows) is list and len(rows)==50 and all(type(r) is dict and type(r.get('id')) is str for r in rows),
        'growth_fifty_actual_transfer_pairs_required')
    result={r['id']:r for r in rows}
    h.need(len(result)==50 and set(result)==set(design.transfer.ids()) and all(set(r)=={'id','native_pointer','analysis_pointer'} and
        type(r['native_pointer']) is str and type(r['analysis_pointer']) is str for r in rows),'growth_transfer_pair_inventory')
    return result

def source_projection(c):
    value=deepcopy(c)
    for k in ('source_prototype_record','binding_source_commit','component_admission','execution_limits','dispatch_limits',
              'capacity_policy','dispatch_claim_directory','parent_bundle','external_data_inputs'):value.pop(k,None)
    value.update(kind='axone_trained_arbor_growth_source',runtime_execution_allowed=False,training_bindings=None,transfer_bindings=None)
    return value

def configuration(source,c,declared=None):
    audit.runtime_schema(c)
    def document(r):
        if declared is not None:return h.source_document(source,declared,r)
        h.need(design.transfer.source_record(source,r['workspace_path'])==r,'growth_registered_source_document_changed')
        return h.read(h.member(source,r['workspace_path']))
    prototype=document(c['source_prototype_record']);host=document(prototype['host_transfer_source_record'])
    design.validate(prototype,host);h.need(source_projection(c)==prototype,'growth_bound_design_changed')
    validate_limits(c['execution_limits']);h.need(c['execution_limits']==limits() and c['dispatch_limits']==dispatch_limits(),
        'growth_declared_resource_limits_changed')
    h.need(c['dispatch_claim_directory']==str(CLAIMS),'growth_claim_directory_changed')
    h.need(re.fullmatch('[0-9a-f]{40}',c['binding_source_commit']) is not None,'growth_binding_revision')
    return prototype

def native_case(data,path,seal,kind,protocol,tests,selected=None):
    pointer=h.verified_pointer(data,path,seal,True);gate=h.member(data,pointer['attempt_relative'])
    recipe=h.read(gate/'source-protocol.json');verdict=h.read(gate/'result.json')
    expected=[selected] if selected else tests
    h.need(recipe['kind']==kind and recipe['protocol_id']==protocol and recipe['runtime_execution_allowed'] is True and set(recipe['expected_test_ids'])==set(tests) and
        verdict['expected_cases']==len(expected) and verdict['selected_test_id']==selected,'growth_native_scope')
    actual=list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
    h.need(len(actual)==len(expected) and {v.get('classname')+'.'+v.get('name') for v in actual}==set(expected) and
        all(v.get('status')=='run' and v.get('result')=='completed' and not list(v.iter('failure')) and not list(v.iter('skipped')) for v in actual),
        'growth_native_XML_inventory')
    source,declared=h.checked_source({'gate':gate,'protocol':recipe})
    return {'pointer':pointer,'pointer_path':Path(path).resolve(strict=True),'gate':gate,'recipe':recipe,'source':source,'declared':declared}

def admission(source,objects,commit,data,path,seal):
    native=native_case(data,path,seal,'axone_trained_arbor_growth_foundations_contract',FOUNDATIONS,foundation_tests(source))
    compared=set()
    for r in native['recipe']['source_records']:
        name=r['workspace_path']
        if name.endswith(('.cpp','.h','.inc')) or name.endswith('CMakeLists.txt'):
            h.need(design.transfer.source_record(source,name)==r,'growth_admitted_Cpp_changed:'+name);compared.add(name)
    h.need({'Tests/Integration/Support/AxoneTrainedArborGrowth.inc','Tests/Integration/Support/AxoneArborGrowthPlan.h'}<=compared,
        'growth_current_decoder_not_admitted')
    runtime=h.read(native['gate']/'runtime.json');trees={}
    def git(repo,*args):return subprocess.check_output([t.GIT,'-C',str(repo),*args]).decode().strip()
    for prefix in ('Libraries/Nmsdk-PulseLib','Rdk'):
        current=git(objects,'ls-tree',commit,prefix).split()[2];previous=runtime['source_closure'][prefix]['head']
        trees[prefix]=git(objects/prefix,'rev-parse',current+'^{tree}')
        h.need(trees[prefix]==git(objects/prefix,'rev-parse',previous+'^{tree}'),'growth_admitted_library_changed:'+prefix)
    return e.pointer_record(data,path,native['pointer']),trees

def transfer_parent(data,row,p5,item,codec,seal):
    case=row['id'];native=native_case(data,h.member(data,row['native_pointer']) if not Path(row['native_pointer']).is_absolute() else Path(row['native_pointer']),
        seal,'axone_trained_arbor_transfer_contract',t.PROTOCOL,[t.TEST_PREFIX+i for i in sorted(design.transfer.ids())],t.TEST_PREFIX+case)
    apath=h.member(data,row['analysis_pointer']) if not Path(row['analysis_pointer']).is_absolute() else Path(row['analysis_pointer'])
    ap=h.verified_pointer(data,apath,seal,False);folder=h.member(data,ap['attempt_relative']);result=h.read(folder/'result.json')
    runtime=h.read(native['gate']/'runtime.json');source=native['source'];declared=native['declared']
    index=h.read(source/(t.RUNTIME+'conditions.json'));c=h.source_document(source,declared,index['configurations'][case])
    t.runtime_configuration(source,c,declared)
    admitted,_=t.admissions(source,source,runtime['source_closure']['root']['head'],data,
        {k:h.member(data,r['archive_relative']) for k,r in c['component_admissions'].items()},seal)
    h.need(admitted==c['component_admissions'] and c['training_binding']==t.binding_for(data,p5,item) and
        h.sha(item['condition_raw'])==c['training_condition_sha256'],'growth_transfer_actual_P5_parent_changed')
    t.check_external_inputs(data,c)
    h.need(result['kind']=='axone_trained_arbor_transfer_analysis' and result['analysis_complete'] is True and
        result['native_execution_verified'] is True and result['condition_id']==case and result['span_ms']==p5['span'] and
        result['windows']==3 and result['samples']==90003 and result['all_three_raw_recordings_bytewise_equal'] is True and
        result['classification_evaluated'] is False and result['native_manifest_sha256']==native['pointer']['manifest']['sha256'] and
        result['native_pointer_sha256']==record(native['pointer_path'])['sha256'] and result['source_closure']==runtime['source_closure'] and
        result['training_complete'] is item['entry']['training_complete'] and result['training_state']==item['entry']['training_state'] and
        result['parent_native_manifest_sha256']==p5['native']['pointer']['manifest']['sha256'] and
        result['parent_analysis_manifest_sha256']==p5['analysis_pointer']['manifest']['sha256'],'growth_transfer_independent_result_scope')
    own=SCRIPTS+'arbor_transfer_audit.py';h.need(own in declared and result['producer_sha256']==h.sha((source/own).read_bytes()),
        'growth_transfer_reader_producer_changed')
    dependencies=result['reader_dependencies'];names=set()
    for r in dependencies:
        name=r['workspace_path'];actual=h.member(source,name).read_bytes().replace(b'\r\n',b'\n')
        h.need(name not in names and h.sha(actual)==r['canonical_lf_sha256'],'growth_transfer_reader_dependency_changed');names.add(name)
        if name in declared:h.need(r['canonical_lf_sha256']==declared[name]['canonical_lf_sha256'],'growth_declared_reader_dependency_changed')
        else:
            prefix=next((v for v in ('Bin','Libraries/Nmsdk-PulseLib','Rdk') if name.startswith(v+'/')),None)
            repo=source/prefix if prefix else source;head=runtime['source_closure'][prefix or 'root']['head']
            relative=name[len(prefix)+1:] if prefix else name
            blob=subprocess.check_output([t.GIT,'-C',str(repo),'show',head+':'+relative]).replace(b'\r\n',b'\n')
            h.need(blob==actual,'growth_reader_dependency_not_the_recorded_Git_blob')
    h.need({own,SCRIPTS+'arbor_transfer_runtime.py',SCRIPTS+'main_evaluation_lineage.py'}<=names,'growth_transfer_reader_dependency_inventory')
    mutations=result['mutation_checks'];h.need(len(mutations)==6 and all(v['rejected'] is True for v in mutations) and
        {v['id'] for v in mutations}=={'same_missing_last_sample_in_all_three','same_wrong_clock_in_all_three',
            'same_wrong_source_in_all_three','one_ULP_joint_waveform_change','event_metadata_disagrees_with_samples',
            'self_consistent_archive_with_wrong_training_lineage'},'growth_transfer_independent_mutation_inventory')
    artifacts=native['gate']/'native-gate/native/AxoneTrainedArborTransfer'/case;study=h.read(artifacts/'study.json')
    records={r['path']:r for r in study['artifacts']};h.need(len(records)==len(study['artifacts']) and study['complete'] is True and
        study['id']==case and {p.name for p in artifacts.iterdir()}=={'study.json',*records},'growth_transfer_artifact_inventory')
    def payload(name):
        r=records[name+'.zlib'];return codec.payload(artifacts,r),dict(r,data_relative_path=(artifacts/r['path']).relative_to(data).as_posix())
    raw,arbor_record=payload('arbor-archive.json');network_raw,_=payload('parent-network.json');report_raw,_=payload('parent-training.json')
    h.need(network_raw==item['archive_raw'] and report_raw==item['report_raw'],'growth_transfer_retained_parent_payload_changed')
    network=json.loads(network_raw);arbor=json.loads(raw);archive=audit.single.archives(network,arbor,report_raw,c)
    h.need(result['archive']==archive,'growth_transfer_archive_analysis_changed')
    binding={'id':case,'native_pointer':e.pointer_record(data,native['pointer_path'],native['pointer']),
        'analysis_pointer':e.pointer_record(data,apath,ap),'arbor_archive':arbor_record}
    return binding,{'network_raw':network_raw,'report_raw':report_raw,'arbor_raw':raw}

def dependencies(data,c):
    files={}
    def add(role,path):
        path=Path(path).resolve(strict=True);h.need(path.is_relative_to(data),'growth_external_dependency_outside_data')
        key=str(path);value={'path':key,**record(path)}
        if key not in files:files[key]=dict(value,roles=[])
        h.need({k:v for k,v in files[key].items() if k!='roles'}==value,'growth_dependency_changed_during_inventory')
        files[key]['roles'].append(role)
    add('archive_marker',data/'archive.root.json');add('component_admission',h.member(data,c['component_admission']['archive_relative']))
    for case in sorted(c['training_bindings']):
        p=c['training_bindings'][case];q=c['transfer_bindings'][case]
        for key in ('native_pointer','analysis_pointer','cold_analysis_pointer'):add(case+':training:'+key,h.member(data,p[key]['archive_relative']))
        for key in ('archive','training_report'):add(case+':training:'+key,h.member(data,p[key]['data_relative_path']))
        for key in ('native_pointer','analysis_pointer'):add(case+':transfer:'+key,h.member(data,q[key]['archive_relative']))
        add(case+':transfer:arbor_archive',h.member(data,q['arbor_archive']['data_relative_path']))
    return [dict(v,roles=sorted(v['roles'])) for _,v in sorted(files.items())]

def external_inputs(data,c):
    bundle=c['parent_bundle'];paths=[('archive_marker',data/'archive.root.json'),
        ('component_admission',h.member(data,c['component_admission']['archive_relative'])),
        ('parent_dependency_bundle',h.member(data,bundle['data_relative_path'])),
        ('parent_bundle_seal',h.member(data,bundle['pointer']['archive_relative']))]
    return [{'name':name,'path':str(path),**record(path)} for name,path in paths]

def check_dependency_document(document,data,c):
    h.need(document=={'kind':'axone_trained_arbor_growth_parent_dependencies','schema_version':1,'span_ms':c['span_ms'],
        'dependencies':dependencies(data,c)},'growth_parent_bundle_role_or_dependency_changed')

def check_bundle(data,c,seal):
    b=c['parent_bundle'];path=h.member(data,b['data_relative_path']);h.need(record(path)=={k:b[k] for k in ('bytes','sha256')},'growth_parent_bundle_changed')
    pointer=h.verified_pointer(data,h.member(data,b['pointer']['archive_relative']),seal,False)
    h.need(e.pointer_record(data,h.member(data,b['pointer']['archive_relative']),pointer)==b['pointer'] and
        path.parent==h.member(data,pointer['attempt_relative']),'growth_bundle_not_in_closed_parent_package')
    result=h.read(path.parent/'result.json');document=h.read(path)
    h.need(result['kind']=='axone_trained_arbor_growth_binding' and result['analysis_complete'] is True and result['models_executed'] is False and
        result['binding_source_commit']==c['binding_source_commit'] and result['parents']==50 and result['spans_ms']==list(design.transfer.SPANS),
        'growth_parent_bundle_result_scope')
    check_dependency_document(document,data,c)
    expected=external_inputs(data,c)
    h.need(c['external_data_inputs']==expected and len({r['path'] for r in expected})==4 and
        sum(r['bytes'] for r in expected)<128*1024**2-4096,'growth_external_input_envelope')

def recheck(source,objects,commit,data,c,seal):
    configuration(source,c);admitted,trees=admission(source,objects,commit,data,h.member(data,c['component_admission']['archive_relative']),seal)
    h.need(admitted==c['component_admission'],'growth_component_pointer_changed')
    first=c['training_bindings'][c['id']]
    p5=e.parent(data,h.member(data,first['native_pointer']['archive_relative']),h.member(data,first['analysis_pointer']['archive_relative']),
        h.member(data,first['cold_analysis_pointer']['archive_relative']),seal)
    codec=h.load('growth_verified_parent_codec',source/(SCRIPTS+'Analyze-Server15CanonicalStudy.py'));parents={}
    for case in sorted(c['training_bindings']):
        item=e.training_entry(data,p5,case,codec);h.need(t.binding_for(data,p5,item)==c['training_bindings'][case],'growth_P5_binding_changed')
        q=c['transfer_bindings'][case];binding,raw=transfer_parent(data,{'id':case,'native_pointer':q['native_pointer']['archive_relative'],
            'analysis_pointer':q['analysis_pointer']['archive_relative']},p5,item,codec,seal)
        h.need(binding==q,'growth_transfer_binding_changed');parents[case]=raw
    check_bundle(data,c,seal);return {'parents':parents,'component_admission':admitted,'production_library_trees':trees}

def source_names(source):
    return sorted(set(design.source_names(source))|set(t.OWN)|set(e.source_names(source))|set(OWN)|
        {design.SOURCE+i+'.json' for i in design.transfer.ids()}|{design.SOURCE+'manifest.json'})

def bind(source,objects,commit,data,admission_path,pairs,cold_path,transfer_rows,capacity_directory,bundle_directory,output):
    h.need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',commit),'growth_binding_server_and_revision')
    transfers=complete_transfer_pairs(transfer_rows)
    h.need(len(pairs)==5 and not output.exists() and output.resolve().is_relative_to(CONTROL) and not output.resolve().is_relative_to(source),
        'growth_fresh_output_and_five_P5_parents_required')
    seal=h.load('growth_binding_seal',source/(SCRIPTS+'Seal-Server15Attempt.py'));data,marker,_=seal.root_identity(data,h.ARCHIVE)
    admitted,trees=admission(source,objects,commit,data,admission_path,seal);parents={}
    for native,analysis in pairs:
        parent=e.parent(data,native,analysis,cold_path,seal);h.need(parent['span'] not in parents,'growth_duplicate_P5_span');parents[parent['span']]=parent
    h.need(set(parents)==set(design.transfer.SPANS),'growth_all_five_closed_spans_required')
    codec=h.load('growth_bind_codec',source/(SCRIPTS+'Analyze-Server15CanonicalStudy.py'));training_bindings={};transfer_bindings={}
    for case in sorted(transfers):
        span=int(case.split('_',1)[0][4:]);item=e.training_entry(data,parents[span],case,codec)
        training_bindings[case]=t.binding_for(data,parents[span],item)
        transfer_bindings[case],_=transfer_parent(data,transfers[case],parents[span],item,codec,seal)
    bundle_directory=bundle_directory.resolve();h.need(bundle_directory.is_relative_to(data/'Bindings') and not bundle_directory.exists(),'growth_fresh_parent_bundle_directory')
    bundle_directory.mkdir(parents=True);prototypes=h.read(source/(design.SOURCE+'manifest.json'))['configurations']
    h.need(set(prototypes)==set(design.transfer.ids()),'growth_all_fifty_prototypes_required')
    for span in design.transfer.SPANS:
        ids=[i for i in training_bindings if i.startswith(f'span{span}_')]
        c={'component_admission':admitted,'training_bindings':{i:training_bindings[i] for i in ids},'transfer_bindings':{i:transfer_bindings[i] for i in ids}}
        (bundle_directory/f'span{span}.json').write_bytes(design.transfer.encoded({'kind':'axone_trained_arbor_growth_parent_dependencies',
            'schema_version':1,'span_ms':span,'dependencies':dependencies(data,c)}))
    (bundle_directory/'result.json').write_bytes(design.transfer.encoded({'kind':'axone_trained_arbor_growth_binding','schema_version':1,
        'analysis_complete':True,'models_executed':False,'binding_source_commit':commit,'parents':50,'spans_ms':list(design.transfer.SPANS)}))
    seal_id=bundle_directory.name
    with redirect_stdout(io.StringIO()):seal.seal(argparse.Namespace(data_root=data,archive_id=h.ARCHIVE,attempt=bundle_directory,
        role='analysis',seal_id=seal_id,maximum_bytes=8*1024**2,maximum_files=8))
    pointer_path=data/'Seals'/seal_id/'pointer.archive.json';pointer=h.verified_pointer(data,pointer_path,seal,False)
    bundle_pointer=e.pointer_record(data,pointer_path,pointer)
    capacity_directory=capacity_directory.resolve();h.need(capacity_directory.is_relative_to(CONTROL),'growth_capacity_registry_scope')
    pool=DiskCapacity(capacity_directory) if capacity_directory.exists() else DiskCapacity.create(capacity_directory,data,h.ARCHIVE,marker['volume_serial'],CAPACITY_BYTES)
    h.need(pool.capability['capacity_bytes']==CAPACITY_BYTES and pool.capability['storage_id']==h.ARCHIVE and
        pool.capability['volume_serial']==marker['volume_serial'] and Path(pool.capability['disk_root']).resolve(strict=True)==data,'growth_capacity_volume')
    output.mkdir(parents=True);files={};configurations={}
    def write(name,value):
        raw=design.transfer.encoded(value);h.need(len(raw)<=1024**2 and name not in files,'growth_bound_file_size')
        path=output/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);files[name]=raw
    for case,r in sorted(prototypes.items()):
        h.need(design.transfer.source_record(source,r['workspace_path'])==r,'growth_prototype_changed');c=deepcopy(h.read(source/r['workspace_path']))
        span=c['span_ms'];ids=[i for i in training_bindings if i.startswith(f'span{span}_')];bp=bundle_directory/f'span{span}.json'
        c.update(kind=KIND,runtime_execution_allowed=True,source_prototype_record=r,binding_source_commit=commit,component_admission=admitted,
            training_bindings={i:training_bindings[i] for i in ids},transfer_bindings={i:transfer_bindings[i] for i in ids},
            parent_bundle={'data_relative_path':bp.relative_to(data).as_posix(),**record(bp),'pointer':bundle_pointer},
            execution_limits=limits(),dispatch_limits=dispatch_limits(),capacity_policy={'registry_directory':str(pool.directory),
            'capability_record':record(pool.directory/'capability.json')},dispatch_claim_directory=str(CLAIMS))
        c['external_data_inputs']=external_inputs(data,c);configuration(source,c);check_bundle(data,c,seal)
        name=design.RUNTIME+case+'.json';write(name,c);configurations[case]=design.transfer.source_record(output,name)
    write(design.RUNTIME+'conditions.json',{'kind':'axone_trained_arbor_growth_index','schema_version':1,'runtime_execution_allowed':True,
        'configurations':configurations,'bound_condition_ids':sorted(configurations),'protocol_id':PROTOCOL,'models_executed':False})
    names=set(source_names(source))|set(files);records=[design.transfer.source_record(output if n in files else source,n) for n in sorted(names)]
    declared={r['workspace_path']:r for r in records}
    for r in configurations.values():configuration(source,h.read(output/r['workspace_path']),declared)
    write(BASE+'protocols/'+PROTOCOL+'.json',{'kind':'axone_trained_arbor_growth_contract','schema_version':1,'protocol_id':PROTOCOL,
        'test_target':'Test_PulseLib_StorageComponents','runtime_execution_allowed':True,'source_records':records,
        'expected_test_ids':[TEST_PREFIX+i for i in sorted(configurations)],'bound_condition_ids':sorted(configurations),
        'one_guarded_condition_per_process_required':True,'full_matrix_execution_allowed':False,'component_admission':admitted,
        'production_library_trees':trees,'models_executed_by_binder':False,'scientific_matrix_complete':False})
    return files

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','objects-root','data-root','component-admission','cold-analysis','transfer-pairs-index',
                 'capacity-directory','bundle-directory','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--parent',nargs=2,type=Path,action='append',required=True);a=p.parse_args()
    rows=h.read(a.transfer_pairs_index);h.need(rows['kind']=='axone_trained_arbor_transfer_pairs','growth_actual_pair_index_kind')
    files=bind(a.source_root.resolve(strict=True),a.objects_root.resolve(strict=True),a.root_commit,a.data_root,a.component_admission,
        a.parent,a.cold_analysis,rows['pairs'],a.capacity_directory,a.bundle_directory,a.output)
    print(json.dumps({'files':len(files),'bound_conditions':50,'models_executed':False}));return 0
if __name__=='__main__':raise SystemExit(main())

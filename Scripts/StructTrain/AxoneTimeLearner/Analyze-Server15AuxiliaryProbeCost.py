"""Audit a preliminary one-case auxiliary profile; never accept the failed full group."""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import traceback
import xml.etree.ElementTree as ET

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def module(path,expected,name):
    require(sha(path)==expected,'auxiliary_audit_dependency_changed')
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','reference-pointer','archive-adapter','cost-helper','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','cost-helper-sha256'):parser.add_argument('--'+name,required=True)
    parser.add_argument('--logging-contrast',action='store_true')
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    adapter=module(args.archive_adapter,args.archive_adapter_sha256,'auxiliary_cost_archive');data,_,_=adapter.root_identity(args.data_root,args.archive_id)
    output=args.output.resolve();require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_auxiliary_cost_audit_required');output.mkdir(parents=True)
    selected=({'id':'aux-calculation-logging-01','base':'5381810580e5bc600682898a8d28a9b2c6d36b70',
        'case':'AxoneCalculationLoggingCheck.PropertyDumpPolicyPreservesEverySampleAndPhysicalGuard',
        'origin':'18f4d49a2a73e60350d5c2dd325215d40767e733','blob':'79f3805fca804a4672e0088310de433aec24348e','folder':'calculate_logging_cost'}
        if args.logging_contrast else {'id':'aux-probe-cost-input-id-01','base':'ea1789b8ee7369d46bb3269df1ffc65fd486e7b8',
        'case':'AxoneProbeCostCheck.PairedTimersPreserveEverySampleAndPhysicalGuard',
        'origin':'5a024451fe224b34b932a1c3c674faabdfd27e01','blob':'21544e72ae5d7fcf31871b0f56cb91ffa38de687','folder':'probe_cost'})
    result={'kind':'axone_auxiliary_calculation_logging_analysis' if args.logging_contrast else 'axone_auxiliary_probe_cost_analysis',
        'schema_version':1,'analysis_complete':False,'scientific_verdict':None,
        'model_executed':False,'auxiliary_profile_only':True,'full_thirteen_case_group_accepted':False,'producer_sha256':sha(Path(__file__))}
    try:
        for pointer in (args.gate_pointer,args.reference_pointer):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer,maximum_bytes=8*1024**3,maximum_files=20000))
        gp,rp=read(args.gate_pointer),read(args.reference_pointer)
        for pointer in (gp,rp):
            status=pointer['status'];require(status['role']=='native' and status['native_checks_passed'] is True and status['validity']=='valid' and
                status['process_closure']=='bound_windows_job_closed' and status['process_evidence']['runtime_provenance']=='loaded_files_captured' and
                status['process_evidence']['cooperative_capture']=='completed','captured_closed_auxiliary_and_reference_jobs_required')
        require(gp['attempt_relative']=='NativeChecks/'+selected['id'] and
            rp['attempt_relative']=='NativeChecks/managed-m4-pilot-full-ec479435-01','declared_auxiliary_and_reference_attempts_required')
        gate=data/gp['attempt_relative'];verdict=read(gate/'result.json');recipe=read(gate/'diagnostic-recipe.json');build=read(gate/'auxiliary-build.json')
        case=selected['case']
        require(verdict['complete'] is True and verdict['native_checks_passed'] is True and verdict['auxiliary_diagnostic_only'] is True and
            verdict['acceptance_build'] is False and verdict['expected_cases']==1 and recipe['expected_test_ids']==[case] and
            verdict['base_source_commit']==recipe['base_source_commit']==selected['base'] and
            verdict['source_overrides']==recipe['overrides']==build['source_overrides'],'exact_auxiliary_source_override_scope_required')
        require(recipe['overrides'][0]['content_changed_from_base'] is False and recipe['overrides'][1]['content_changed_from_base'] is True and
            recipe['overrides'][1]['origin_commit']==selected['origin'] and
            recipe['overrides'][1]['git_blob']==selected['blob'],'declared_auxiliary_fixture_change_required')
        cases=list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
        require(len(cases)==1 and cases[0].get('classname')+'.'+cases[0].get('name')==case and
            cases[0].get('status')=='run' and cases[0].get('result')=='completed' and
            not list(cases[0].iter('failure')) and not list(cases[0].iter('skipped')),'exact_successful_auxiliary_case_required')
        helper=module(args.cost_helper,args.cost_helper_sha256,'auxiliary_cost_measurement_auditor')
        raw_reference=data/rp['attempt_relative']/'native-gate/native/AxoneManagedPilot/span25_c25pf/probe0.csv'
        reference=b''.join(raw_reference.read_bytes().splitlines(keepends=True)[:3002]);folder=gate/'native-gate/native/AxoneManagedPilot'/selected['folder']
        require({p.name for p in folder.iterdir()}=={'initial-identity.json','cost.json',*[f'run{i}.csv' for i in range(6)]},
            'auxiliary_cost_primary_inventory_changed')
        initial=read(folder/'initial-identity.json');prior=read(raw_reference.with_suffix('.json'))['identity']
        for name in ('kind','schema_version','source','frequency_hz','root_order','paths'):
            require(initial[name]==prior[name],'auxiliary_initial_source_or_layout_differs_from_pilot')
        report=read(folder/'cost.json');csvs={f'run{i}':(folder/f'run{i}.csv').read_bytes() for i in range(6)}
        options={'logging_contrast':True} if args.logging_contrast else {}
        rows=helper.check_payload(report,csvs,reference,**options);mutations=[]
        controls=[('false_source_tick',lambda value:value['runs'][0]['source_ticks'].__setitem__(0,12)),
            ('missing_tree_read',lambda value:value['runs'][1].__setitem__('tree_full_reads','0'))]
        if args.logging_contrast:controls+=[('foreign_logger_mask',lambda value:value['runs'][1].__setitem__('logger_system_mask',0)),
            ('missing_guard_calls',lambda value:value['runs'][1].__setitem__('checks','3001'))]
        for label,change in controls:
            changed=copy.deepcopy(report);change(changed)
            try:helper.check_payload(changed,csvs,reference,**options)
            except RuntimeError as error:mutations.append({'name':label,'rejected':True,'reason':str(error)})
            else:raise RuntimeError('auxiliary_mutation_not_rejected:'+label)
        result.update(analysis_complete=True,rows=rows,mutation_controls=mutations,input_manifest_sha256=gp['manifest']['sha256'],
            reference_manifest_sha256=rp['manifest']['sha256'],accepted_prefix_sha256=hashlib.sha256(reference).hexdigest(),
            all_six_full_windows_equal_to_accepted_prefix=True,cost_helper_sha256=args.cost_helper_sha256,
            scope='Preliminary unchanged-physics cost profile from an explicitly declared auxiliary relink. Six exact primary windows and observer counters checked independently; full thirteen-case clean-SDK validation and any optimization remain separate.')
        if args.logging_contrast:
            pairs=[]
            for index in range(0,6,2):
                verbose=helper.integer(report['runs'][index]['calculate_ns']);quiet=helper.integer(report['runs'][index+1]['calculate_ns'])
                pairs.append({'pair':index//2,'property_dump_calculate_ns':str(verbose),'without_property_dump_calculate_ns':str(quiet),
                    'calculate_ratio_without_to_with':quiet/verbose})
            result.update(logging_pairs=pairs,only_property_dump_bit_changed=True,
                scope='Auxiliary comparison changes only logger system bit 4 between full windows. All six use the same physical graph, enabled observer timers and complete guards. Every CSV byte matches the accepted M4 prefix; all observer calls/read inventories verified. This does not accept a clean SDK or any new scientific condition.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'windows':len(result.get('rows',[])),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())

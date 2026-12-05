"""One fixed physical control in a live, owned one- or ten-worker group."""
import argparse,hashlib,os,shutil,socket,sys,time,traceback
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import qualified_runtime_control as c
import qualified_axone_runtime as q

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('contract','local-data','runtime-manifest','native-group-ticket'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();node=socket.gethostname().upper();value=c.read(a.contract);c.validate(value,node);c.producers(value,Path(__file__).parent)
    source=Path(r'C:\Projects\nmsdk-axone-sdks')/value['compiled_root_commit'][:8]
    sys.path.insert(0,str(source));git=Path(r'C:\Program Files\Git\cmd\git.exe')
    if node=='AQUA3060':git=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
    os.environ['PATH']=str(git.parent)+';'+os.environ.get('PATH','')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import admit,inventory
    data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True)
    context=q.load(value['runtime_profile'],node,data,value['metadata_pointer'])
    c.need(value['runtime_fingerprint']==context['runtime']['runtime_fingerprint'],'control_captured_fingerprint')
    primary=q.reference(data,value['primary_claim']);claim=c.read(primary);ticket=c.read(q.reference(data,value['capacity_ticket']))
    c.need(claim['kind']=='axone_qualified_runtime_control_claim'and claim['primary_identity']==value['primary_identity']and
        claim['attempt_id']==value['attempt_id']and claim['execution_node']==node,'control_permanent_claim')
    c.need(ticket['kind']=='axone_main_disk_reservation'and ticket['attempt_id']==value['attempt_id']and
        ticket['case_id']==c.NODES[node]+'_'+value['compiled_root_commit'][:8]+'_'+value['case_id']and
        ticket['root_commit']==value.get('reservation_root_commit',value['producer_root_commit'])and ticket['reserved_bytes']==c.LIMITS['reserved_primary_bytes']and
        ticket['purpose']=='native'and ticket['storage_id']==c.ARCHIVE and ticket['volume_serial']=='CC129017','control_central_ticket')
    local=a.local_data.resolve(strict=True);allowed=Path(r'C:\Projects\nmsdk-axone-staging').resolve(strict=True)
    suffix={'inventory-and-canonical-ticket-v2':'-metadata-v2','archive-role-v3':'-metadata-v3'}.get(value.get('metadata_revision'),'')
    c.need(local.is_relative_to(allowed)and local.name==c.label(value['runtime_profile'],node,'serial').replace('-serial-','-group-')+'-'+('serial'if value['control_role']=='serial'else'parallel')+suffix,'control_private_stage')
    output=local/'NativeChecks'/value['attempt_id'];runtime=local/'Runtime'/value['case_id']
    if 'reservation_root_commit'in value:
        from qualified_control_prestart import verify
        verify(value,data,local,primary)
    manifest=c.read(a.runtime_manifest);c.need(manifest['runtime_fingerprint']==value['runtime_fingerprint']and
        Path(manifest['executable']['path']).parent==runtime,'control_private_manifest')
    protocol=source/(c.BASE+'protocols/P5-local-m4-observer-control-v3.json')
    def admission():return admit(a.native_group_ticket.resolve(strict=True),source_root=source,source_root_commit=value['compiled_root_commit'],
        data_root=local,archive_id=c.ARCHIVE,runtime=runtime,protocol=protocol,selected_test_id=c.TEST,output=output,
        memory_bytes=c.LIMITS['native_memory_bytes'],wall_seconds=c.LIMITS['native_wall_seconds'])
    before=admission();closure=source_closure(source);c.need(closure==context['runtime']['source_closure'],'control_source_unchanged')
    c.need(not output.exists(),'control_no_native_retry');output.mkdir(parents=True)
    result=dict(kind='axone_qualified_runtime_physical_control',schema_version=1,runtime_profile=value['runtime_profile'],
        control_role=value['control_role'],compiled_root_commit=value['compiled_root_commit'],execution_node=node,
        producer_root_commit=value['producer_root_commit'],complete=False,native_checks_passed=False,
        expected_cases=1,selected_test_id=c.TEST,models_requested=True,models_executed=False,
        plasticity_enabled=False,scientific_matrix_executed=False)
    try:
        c.write(primary.with_suffix('.started.json'),dict(kind='axone_qualified_runtime_control_start',attempt_id=value['attempt_id'],
            execution_node=node,contract=q.record(a.contract),binding=before['worker_binding']))
        shutil.copy2(a.contract,output/'contract.json');c.write(output/'runtime.json',manifest)
        c.write(output/'native-group-admission-before.json',before);c.write(output/'runtime-files-before.json',context['files'])
        c.write(output/'source-protocol.json',dict(kind='axone_local_m4_observer_control_contract',schema_version=1,
            protocol_id='P5-local-m4-observer-control-v3',expected_test_ids=[c.TEST],source_records=context['recipe']['source_records'],
            compiled_root_commit=value['compiled_root_commit'],producer_root_commit=value['producer_root_commit']))
        folder=a.native_group_ticket.resolve(strict=True).parent
        c.write(folder/('ready-'+value['case_id']+'.json'),dict(kind='axone_qualified_runtime_control_ready',
            group_id=before['group_id'],case_id=value['case_id'],binding=before['worker_binding']))
        deadline=time.monotonic()+c.LIMITS['barrier_wall_seconds']
        while not(folder/'release.json').exists():
            c.need(time.monotonic()<deadline,'control_start_barrier_timeout');time.sleep(.05)
        release=c.read(folder/'release.json');expected=['serial']if value['control_role']=='serial'else['p'+str(i).zfill(2)for i in range(10)]
        c.need(release['kind']=='axone_qualified_runtime_control_release'and release['group_id']==before['group_id']and
            release['case_ids']==expected and admission()==before,'control_live_group_release')
        shutil.copy2(folder/'release.json',output/'group-release.json')
        spec=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(output/'runtime.json'),source_root=str(source),
            expected_test_ids=[c.TEST],maximum_wall_seconds=c.LIMITS['native_wall_seconds'],asan_options='',
            cooperative_runtime_capture=True,process_limits=dict(memory_bytes=c.LIMITS['native_memory_bytes'],maximum_processes=8),
            worker_lock=before['slot_lock'],artifact_directories={})
        c.write(output/'gate-specification.json',spec);cancel=output/'resource-cancel.json'
        def monitor(observation):
            total,logs=c.output_bytes(output);reason=None
            if total>=c.LIMITS['maximum_primary_bytes']-2*c.MIB:reason='control_primary_threshold'
            elif logs>=c.LIMITS['maximum_log_bytes']-c.MIB:reason='control_log_threshold'
            elif shutil.disk_usage(local).free<c.LIMITS['minimum_local_free_bytes']:reason='control_local_disk_threshold'
            if reason and not cancel.exists():c.write(cancel,dict(reason=reason,observation=observation))
        result['models_executed']=None
        gate=run_native_gate(output/'gate-specification.json',output/'native-gate',monitor=monitor,cancel_file=cancel)
        after=admission();c.need(after==before and source_closure(source)==closure and
            inventory(runtime)==context['files']==inventory(context['base']),'control_inputs_changed')
        c.write(output/'native-group-admission-after.json',after);c.write(output/'runtime-files-after.json',context['files'])
        process=c.read(output/'native-gate/process/result.json');passed=gate.get('validity')=='valid'and gate.get('assertion_status')=='passed'
        result.update(complete=True,gate=gate,runtime_fingerprint=manifest['runtime_fingerprint'],native_checks_passed=passed,
            models_executed=True if passed else(False if not process['child_resumed']else None))
    except Exception:result['error']=traceback.format_exc()
    c.write(output/'result.json',result);return 0 if result['native_checks_passed']else 1

if __name__=='__main__':raise SystemExit(main())

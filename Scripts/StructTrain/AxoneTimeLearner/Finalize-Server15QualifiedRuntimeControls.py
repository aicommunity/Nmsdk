"""Seal closed controls and check every physical/feedback sample against baseline."""
import argparse,contextlib,importlib.util,io,json,os,socket,sys,traceback,uuid
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import qualified_runtime_control as c
import qualified_axone_runtime as q
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract-directory',type=Path,required=True)
    p.add_argument('--phase',choices=('serial','parallel'),required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    c.need(os.name=='nt'and socket.gethostname().upper()=='AQUA3060','control_finalizer_authority')
    index=c.read(a.contract_directory/'index.json');node=index['execution_node'];profile=index['runtime_profile'];root=index['compiled_root_commit']
    q.metadata_label(profile,node);source=Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8];sys.path.insert(0,str(source))
    os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    spec=importlib.util.spec_from_file_location('qualified_control_finalizer_seal',Path(__file__).parent/'Seal-Server15Attempt.py')
    seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal);seal.root_identity(DATA,c.ARCHIVE)
    out=a.output.resolve();c.need(out.is_relative_to(CTL)and not out.exists(),'control_finalizer_fresh_output');out.mkdir()
    pool=DiskCapacity(index['capacity_registry']);serial=c.label(profile,node,'serial')
    roles=['serial']if a.phase=='serial'else['p'+str(i).zfill(2)for i in range(10)]
    state=dict(kind='axone_qualified_runtime_control_reading',finished=False,complete=False,models_executed=False,phase=a.phase,cases=[])
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    def sealed(folder,role):
        pointer=DATA/'Seals'/folder.name/'pointer.archive.json'
        if not pointer.exists():
            with contextlib.redirect_stdout(io.StringIO()):seal.seal(argparse.Namespace(data_root=DATA,archive_id=c.ARCHIVE,attempt=folder,
                seal_id=folder.name,role=role,maximum_bytes=4*c.GIB,maximum_files=20000))
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id=c.ARCHIVE,verify_pointer=pointer,maximum_bytes=4*c.GIB,maximum_files=20000))
        return pointer,c.read(pointer)
    def ref(path):return dict(archive_relative=path.relative_to(DATA).as_posix(),**q.record(path))
    save()
    try:
        exemplar=c.read(a.contract_directory/('serial.json'if a.phase=='serial'else'p00.json'))
        suffix={'inventory-and-canonical-ticket-v2':'-metadata-v2','archive-role-v3':'-metadata-v3'}.get(exemplar.get('metadata_revision'),'')
        group=DATA/'Experiments'/(serial.replace('-serial-','-group-')+'-'+a.phase+suffix);closed=c.read(group/'result.json')
        c.need(closed['finished']is True and closed['all_owned_worker_jobs_closed']is True,'control_finalizer_closed_group')
        for role in roles:
            contract=c.read(a.contract_directory/(role+'.json'));c.validate(contract,node);c.need(q.record(a.contract_directory/(role+'.json'))==index['contracts'][role],'control_finalizer_contract')
            label=c.label(profile,node,role);native=DATA/'NativeChecks'/label
            if label in q.ROLE_RECOVERY_LABELS:
                native_pointer=q.control_native_pointer(DATA,label)
                with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id=c.ARCHIVE,
                    verify_pointer=native_pointer,maximum_bytes=4*c.GIB,maximum_files=20000))
                proof=c.read(native_pointer)
            else:native_pointer,proof=sealed(native,'native')
            ticket=c.read(q.reference(DATA,contract['capacity_ticket']))
            pool.commit_closed(ticket['token'],proof['total_bytes'],proof)
            row=dict(role=role,native_pointer=ref(native_pointer),analysis_complete=False);state['cases'].append(row);save()
            process=c.read(native/'native-gate/process/result.json');value=c.read(native/'result.json');c.native_scope(value)
            c.need(value['native_checks_passed']is True and process['execution']=='completed'and process['validity']=='valid'and
                process['returncode']==0 and process['all_processes_closed']is True and process['descendants_terminated']is False and
                process['runtime_provenance']=='loaded_files_captured'and process['cooperative_capture']=='completed','control_finalizer_natural_native')
            name=label+'-analysis-01';analysis=DATA/'Experiments'/name;c.need(not analysis.exists(),'control_finalizer_no_automatic_reader_retry')
            reservation=pool.reserve(name,c.NODES[node]+'_'+root[:8]+'_'+role+'_reader',contract['producer_root_commit'],32*c.MIB,str(uuid.uuid4()),purpose='analysis')
            args=['--data-root',str(DATA),'--archive-id',c.ARCHIVE,'--gate-pointer',str(native_pointer),
                '--baseline-pointer',str(DATA/'Seals/local-m4-smoke-076e0260-01/pointer.archive.json'),
                '--archive-adapter',str(Path(__file__).parent/'Seal-Server15Attempt.py'),'--archive-adapter-sha256',q.sha(Path(__file__).parent/'Seal-Server15Attempt.py'),
                '--output',str(analysis)]
            with OwnedWorker(python=sys.executable,entry=source/(c.SCRIPTS+'Analyze-Server15LocalFeedbackM4Control.py'),arguments=args,
                output=DATA/'Reviews'/(name+'-job'),memory_bytes=2*c.GIB,maximum_processes=8,maximum_wall_seconds=1200)as worker:job=worker.wait()
            row['reader_owned_job']=job;save();pointer,readerproof=sealed(analysis,'analysis')
            pool.commit_analysis_closed(c.read(reservation)['token'],readerproof,job)
            actual=c.read(analysis/'result.json')
            c.need(job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and
                job['descendants_terminated']is False and actual['analysis_complete']is True and actual['windows']==9 and
                actual['samples_per_window']==30001 and len(actual['trace_pairs'])==9 and
                all(pair[k]['bytewise_equal']is True for pair in actual['trace_pairs']for k in('trace','feedback_trace')),'control_finalizer_all_samples')
            row.update(analysis_pointer=ref(pointer),analysis_complete=True);save()
        if a.phase=='parallel':
            admitted=DATA/'Experiments'/(serial.replace('-serial-','-numerical-'));c.need(not admitted.exists(),'control_admission_no_overwrite')
            reservation=pool.reserve(admitted.name,c.NODES[node]+'_'+root[:8]+'_numerical',contract['producer_root_commit'],32*c.MIB,str(uuid.uuid4()),purpose='analysis')
            with OwnedWorker(python=sys.executable,entry=Path(__file__).parent/'Analyze-Server15QualifiedRuntimeAdmission.py',
                arguments=['--contract-directory',str(a.contract_directory),'--output',str(admitted)],
                output=DATA/'Reviews'/(admitted.name+'-job'),memory_bytes=2*c.GIB,maximum_processes=8,maximum_wall_seconds=1200)as worker:job=worker.wait()
            state['numerical_reader_owned_job']=job;save()
            pointer,proof=sealed(admitted,'analysis')
            pool.commit_analysis_closed(c.read(reservation)['token'],proof,job)
            c.need(job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and
                job['descendants_terminated']is False,'control_numerical_reader_natural')
            context=dict(root=root,node=node,runtime=dict(runtime_fingerprint=contract['runtime_fingerprint']))
            q.numerical_admission(context,DATA,ref(pointer),seal)
            state['numerical_admission_pointer']=ref(pointer)
        state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return 0 if state['complete']else 1

if __name__=='__main__':raise SystemExit(main())

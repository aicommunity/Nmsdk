"""Read12 immutable real495 Train windows and qualify physical-image joining.

No old test suite, compiler, simulator, new training or whole-parent claim.
The genuine Native parent keeps running independently in its original Job.
"""
import ast
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import zlib

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-parent498-source-01'
OUT=D/'Reviews/p8-parent498-prefix12-01'
JOB=C/'p8-parent498-job-01'
PRIMARY=D/'NativeChecks/p8-scientific495-span25-r01-seq-01'
WINDOW=PRIMARY/'native-gate/native/P8ScientificTrainCal'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB,GIB=1024**2,1024**3


def need(condition,reason):
    if not condition:raise ValueError('P8_parent498_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'changed_file')
    return dict(bytes=before.st_size,sha256=sha)


def read(path,maximum=MIB):
    need(0<Path(path).stat().st_size<=maximum,'bounded_metadata');return json.loads(Path(path).read_bytes())


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=4*MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(commit,name,repo=CACHE):
    done=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(done.returncode==0 and 0<len(done.stdout)<=MIB,'published_git_blob');return done.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False


def declaration():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_parent498_source' and len(own['files'])==16,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    link=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(link.returncode==0 and link.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and p==dict(
        kind='axone_P8_scientific_parent498_prefix_reading',schema_version=1,actual_parent_attempt='p8-scientific495-span25-r01-seq-01',
        immutable_prefix_windows=12,new_actual_output_fault_controls=3,typed_actual_threshold_checks=1,
        old_source_test_suites_repeated=False,whole_parent_accepted=False,actual_Cal_stream_qualified=False,
        actual_postcal_export_qualified=False,models_allowed=False,compiler_allowed=False,native_replay_allowed=False,full_P8_accepted=False,
        maximum_output_bytes=256*MIB,limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),'published_scope')
    prior=D/'Reviews/p8-parent497-helpers-01'
    need(natural(read(prior/'owner.json')) and read(prior/'verification.json')['complete'] is True and record(prior/'verification.json')==dict(
        bytes=697,sha256='e4aa6a8fe4b5b25c0ffc7b58807435a020f10219f4a4ced66329db2cfd3dce14'),'retained497_not_repeated')
    return own,p


def actual_json(path,artifacts,protected):
    before=record(path);need(4<before['bytes']<=128*MIB,'closed_JSON_size');raw=path.read_bytes();declared=int.from_bytes(raw[:4],'big')
    need(0<declared<=128*MIB,'bounded_actual_JSON_size');decoder=zlib.decompressobj();decoded=decoder.decompress(raw[4:],declared+1)
    need(len(decoded)==declared and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,'closed_actual_QCompress')
    reference=dict(path=path.name,stored_bytes=len(raw),stored_sha256=before['sha256'],raw_bytes=len(decoded),raw_sha256=hashlib.sha256(decoded).hexdigest(),encoding='qt-qcompress-zlib-v1')
    protected[str(path)]=before;return artifacts.json_record(path.parent,reference)


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,native_replayed=False,
        whole_parent_accepted=False,full_P8_accepted=False,actual_Cal_stream_qualified=False,actual_postcal_export_qualified=False)
    try:
        own,p=declaration();sys.path.insert(0,str(SDK));sys.path.insert(0,str(OWN))
        load('Scripts.StructTrain.TimeLearner.model_identity',OWN/'model_identity.py')
        for name in ('joint_calibration_observation','joint_calibration_series','framed_artifacts','durable_arbor_store_reading',
                     'native_threshold_proposal_reading','native23_calibration_reading','durable_store_case_reading'):
            load('Scripts.StructTrain.AxoneTimeLearner.'+name,OWN/(name+'.py'))
        for name in ('native_evidence','probe_diagnostics'):load('Scripts.StructTrain.TimeLearner.'+name,OWN/(name+'.py'))
        artifacts=load('p8_scientific_artifact_reading',OWN/'p8_scientific_artifact_reading.py')
        streaming=load('p8_streaming_calibration_reading',OWN/'p8_streaming_calibration_reading.py')
        load('p8_scientific_dense_reading',OWN/'p8_scientific_dense_reading.py')
        parent=load('p8_scientific_parent_reading',OWN/'p8_scientific_parent_reading.py')
        condition=read(PRIMARY/'runtime-case.json');need(record(PRIMARY/'runtime-case.json')==dict(bytes=36034,
            sha256='7f59257d3c537c1b59ef84d9e7c46fb16e2421786fc020ddb8daf628078440a9'),'actual_condition')
        protected={str(PRIMARY/'runtime-case.json'):record(PRIMARY/'runtime-case.json')};initial=actual_json(WINDOW/'initial-fingerprints.json.zlib',artifacts,protected)
        train=parent.ManagedTrainStream(condition,initial,OUT);readings=[];controls=[]
        for ordinal in range(p['immutable_prefix_windows']):
            value=actual_json(WINDOW/('train'+str(ordinal)+'.json.zlib'),artifacts,protected)
            qcf=WINDOW/value['traces']['dense']['path'];protected[str(qcf)]=record(qcf)
            if ordinal==0:
                # This is the actual full physical image, not a decimal fixture.
                _,_,expected=sys.modules['Scripts.StructTrain.AxoneTimeLearner.native23_calibration_reading'].identity(value['receiver_model_identity'])
                actual,_=streaming.threshold(value['receiver_model_identity']);need(actual==expected==initial['recipients'][0]['threshold'],'actual_binary64_threshold')
                def rejected(name,operation):
                    try:operation()
                    except (ValueError,KeyError,TypeError,IndexError):controls.append(name)
                    else:raise ValueError('P8_parent498_fault_accepted_'+name)
                wrong=copy.deepcopy(value['receiver_model_identity']);zone=next(n for n in wrong['model']['nodes'] if n['path']=='$.LTZone')
                zone['parameters']['Threshold']['data']=dict(type='decimal',value='1');wrong['sha256']=parent.digest(wrong['model'])
                rejected('wrong_typed_threshold_with_recomputed_image_hash',lambda:streaming.threshold(wrong))
                for name,path in [('fixed_reference_delay','$.Leaf4.Delay1'),('shared_node_threshold','$.Stem.Segment1.LTZone')]:
                    history=parent.TreeHistory(condition);history.observe(value['tree_model_identity'],'R01');wrong=copy.deepcopy(value['tree_model_identity'])
                    node=next(n for n in wrong['model']['nodes'] if n['path']==path);key='DelayTime' if name=='fixed_reference_delay' else 'Threshold'
                    node['parameters'][key]['data']['value']='3ff0000000000000';wrong['sha256']=parent.digest(wrong['model'])
                    rejected(name+'_with_recomputed_image_hash',lambda history=history,wrong=wrong:history.observe(wrong,'R01'))
            checked=train.consume(WINDOW,value);capture=train.captures[value['receiver_id']][-1]
            readings.append(dict(ordinal=ordinal,receiver_id=value['receiver_id'],purpose=value['purpose'],input_index=value['input_index'],
                valid_observation=capture['valid'],model_epoch=capture['epoch'],delay_seconds=capture['delays'],
                measured_peaks=capture['observation']['peaks'],source_ticks=[e['onset_tick'] for e in checked['source_events']],
                terminal_counts=[len(e) for e in checked['receivers'][0]['terminal_events']],scalars=checked['scalars']))
        need(len(controls)==3 and train.scalars==12*450015,'full_new_prefix_and_three_faults')
        need(all(record(path)==ref for path,ref in protected.items()),'immutable_primary_changed')
        save(OUT/'primary-input-records.json',protected);save(OUT/'prefix-reading.json',dict(complete=True,windows=readings,
            actual_source_and_receiver_images_joined=True,whole_training_journal_read=False,whole_parent_accepted=False))
        need(sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file())<=p['maximum_output_bytes'],'whole_output_budget')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],windows=len(readings),
            dense_scalars=train.scalars,actual_output_controls=controls,actual_binary64_threshold_read=True,retained_primary_unchanged=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_new_prefix_reading');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_parent498_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())

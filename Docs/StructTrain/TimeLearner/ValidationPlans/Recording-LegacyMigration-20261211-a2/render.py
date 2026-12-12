import os,sys,json,hashlib,copy,ctypes,subprocess
from pathlib import Path
control=Path(__file__).parent;q=json.loads((control/'request.json').read_bytes());source=Path(q['source']);out=Path(q['output']);fixtures=Path(q['fixtures'])
sys.path.insert(0,str(source))
ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
ctypes.windll.kernel32.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_ulong]
assert ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
assert subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],creationflags=0x08000000).decode().strip()==q['source_commit']
os.environ.update(MPLCONFIGDIR=str(out/'mplconfig'),TEMP=str(out/'tmp'),TMP=str(out/'tmp'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1');(out/'tmp').mkdir()
from Scripts.StructTrain.TimeLearner.native_evidence import load,audit_probe,EvidenceError
from Scripts.StructTrain.TimeLearner.recording_convert import convert,file_hash
from Scripts.StructTrain.TimeLearner.recording_recognition_convert import _bits
from Scripts.StructTrain.TimeLearner.recording_observations import load_recorded_observation
from Scripts.StructTrain.TimeLearner.recognition_trial_evidence import audit_recognition_trial
from Scripts.StructTrain.TimeLearner.calibrated_evidence import audit_calibrated_state
from Scripts.StructTrain.TimeLearner.learned_evidence import load_case
from Scripts.StructTrain.TimeLearner import tree_primary_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.trace_io import probe_rows
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
def inventory(root):return {p.relative_to(root).as_posix():dict(bytes=p.stat().st_size,sha256=file_hash(p)) for p in root.rglob('*') if p.is_file()}
before=inventory(fixtures);assert before==q['fixture_inventory']
converted=out/'converted';converted.mkdir();rows=[]
for model,width in (('Classic',2),('Branch',1)):
    prefix=model+'_2000_N1_learned_boundary_configured_recognition_11_production_calibration_seed'
    for trial in ('0','1','2','3','cancelled','gap'):
        path=fixtures/(prefix+'_calibrated_frozen_trial_'+trial+'.json');legacy=load(path)
        assert legacy['schema_version'] in (1,2)
        layout=q['recognition_layouts'][path.name];target=converted/(model+'-recognition-'+trial)
        options=dict(layout=layout,expected_sha256=file_hash(path),width=width)
        dry=convert(path,target,dry_run=True,**options);assert not target.exists()
        receipt=convert(path,target,**options)
        assert dry['samples']==receipt['samples'] and dry['decoded_binary64_sha256']==receipt['decoded_binary64_sha256']
        assert _bits(load_recorded_observation(target/'trial.json'))==_bits(legacy)
        rows.append(dict(model=model,type='recognition',trial=trial,source_name=path.name,target=target.name,receipt=receipt))
    csv=fixtures/(prefix+'_state_trial_1.csv');packet=csv.with_suffix('.json');target=converted/(model+'-probe')
    options=dict(layout='native-probe-csv',expected_sha256=file_hash(csv),packet_path=packet)
    dry=convert(csv,target,dry_run=True,**options);assert not target.exists()
    receipt=convert(csv,target,**options);assert dry['decoded_binary64_sha256']==receipt['decoded_binary64_sha256']
    rows.append(dict(model=model,type='probe',source_name=csv.name,packet_name=packet.name,target=target.name,receipt=receipt))
assert inventory(fixtures)==before
bundle=tree_primary_bundle.create(dict(original=fixtures,converted=converted),out/'captured',maximum_files=2000,maximum_bytes=256*1024**2)
restored=tree_primary_bundle.restore(out/'captured/result.json',out/'r')
assert inventory(out/'r/original')==before
audits=[];images=[];models={};model_audits={}
for model in ('Classic','Branch'):
    prefix=model+'_2000_N1_learned_boundary_configured_recognition_11_production_calibration_seed'
    package=load(out/'r/original'/(prefix+'_calibrated_state.json'));models[model]=package
    model_audits[model]=audit_calibrated_state(package,load_case(out/'r/original'/(prefix+'_learned_state.json')))
def scientific(observation,package):
    try:return dict(result=audit_recognition_trial(observation,package))
    except EvidenceError as error:return dict(refused=str(error))
for row in rows:
    original=out/'r/original'/row['source_name'];target=out/'r/converted'/row['target']
    if row['type']=='recognition':
        legacy=load(original);decoded=load_recorded_observation(target/'trial.json')
        assert _bits(decoded)==_bits(legacy)
        prefix=row['model']+'_2000_N1_learned_boundary_configured_recognition_11_production_calibration_seed'
        package=models[row['model']]
        a=scientific(legacy,package);b=scientific(decoded,package);assert a==b
        if row['trial'] in ('0','1','2','3'):assert 'result' in a,'complete_native_trial_refused'
        audits.append(dict(model=row['model'],trial=row['trial'],type='recognition',same_scientific_audit=True,audit=a,
                          complete=decoded['complete'],valid=decoded['valid'],reason=decoded['reason']))
        if row['trial'] not in ('0','1'):continue
        samples=decoded['samples'];assert samples
        times=[s['time'] for s in samples]
        fig,axes=plt.subplots(len(samples[0]['soma'])+1,1,figsize=(12,8),sharex=True)
        for i in range(len(samples[0]['soma'])):
            axes[i].plot(times,[s['soma'][i] for s in samples],label='Decoded Soma'+str(i+1))
            overlay=axes[i].twinx();overlay.step(times,[s['stimulus'] for s in samples],where='post',color='#d47b20',alpha=.6)
            overlay.set_ylabel('Actual input');axes[i].set_ylabel('Native model units');axes[i].legend(loc='upper right')
        signal='lt_potential' if legacy['schema_version']==2 else 'lt_output'
        axes[-1].plot(times,[s[signal] for s in samples],label=signal)
        if signal=='lt_potential':axes[-1].axhline(package['threshold'],color='green',linestyle='--',label='Actual scalar threshold')
        for event in decoded['spike_times']:axes[-1].axvline(event,color='purple',linestyle=':')
        axes[-1].set_ylabel('Native model units');axes[-1].set_xlabel('Actual native time [s]');axes[-1].legend()
        fig.suptitle(row['model']+' | legacy migration | '+decoded['label']+' | complete='+str(decoded['complete'])+' valid='+str(decoded['valid'])+'\nSI units unverified; LT potential '+('recorded' if signal=='lt_potential' else 'unavailable'))
        fig.tight_layout();image=out/(row['target']+'.png');fig.savefig(image);plt.close(fig);images.append(file_record(image))
    else:
        packet=load(out/'r/original'/row['packet_name'])
        a=audit_probe(packet,original);b=audit_probe(packet,target/'recording.nmrec');assert a==b
        original_rows=iter(probe_rows(original,packet));converted_rows=iter(probe_rows(target/'recording.nmrec',packet))
        assert next(original_rows)==next(converted_rows)
        import struct,itertools
        count=0
        for left,right in itertools.zip_longest(original_rows,converted_rows):
            assert left is not None and right is not None
            left=[float(x) for x in left];right=[float(x) for x in right]
            assert struct.pack('<'+'d'*len(left),*left)==struct.pack('<'+'d'*len(right),*right);count+=1
        audits.append(dict(model=row['model'],type='probe',samples=count,same_scientific_audit=True,audit=a))
assert inventory(fixtures)==before
result=dict(kind='nmsdk_recording_legacy_corpus_migration_validation',schema_version=1,execution='completed',
    conversions=rows,original_files=len(before),original_bytes=sum(v['bytes'] for v in before.values()),
    original_bytes_preserved=True,local_R0_bundle=bundle,local_restore=restored,model_audits=model_audits,audits=audits,images=images,
    plotting_runtime=plotting_runtime(),Data4_publication_completed=False,visual_review_completed=False,
    historical_unknown_dialects_remain_R0=True,native_execution=False,full_R1_R4_acceptance=False,scientific_verdict=None)
(out/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')

import sys,os,json,logging
from pathlib import Path
c=Path(__file__).parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);out=Path(q['output']);inputs=Path(q['input_root']);sys.path.insert(0,str(source))
os.environ.update(MPLCONFIGDIR=str(out/'mplconfig'),TEMP=str(out/'tmp'),TMP=str(out/'tmp'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1');(out/'tmp').mkdir()
logging.getLogger('matplotlib.font_manager').addFilter(lambda r:r.getMessage()!='Matplotlib is building the font cache; this may take a moment.')
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.recording_observations import load_recorded_observation
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
assert file_record(inputs/'result.json')==q['input_result']
result=load(inputs/'result.json');assert result['Data4_publication_completed']
images=[];bindings=[]
for model in ('Classic','Branch'):
 prefix=model+'_2000_N1_learned_boundary_configured_recognition_11_production_calibration_seed'
 package=load(inputs/'r/original'/(prefix+'_calibrated_state.json'));trial=inputs/'r/converted'/(model+'-recognition-0')/'trial.json';observation=load_recorded_observation(trial)
 assert observation['complete'] and observation['valid'];samples=observation['samples'];times=[s['time'] for s in samples];potential=[s['lt_potential'] for s in samples];threshold=package['threshold']
 fig,axes=plt.subplots(3,1,figsize=(12,9),sharex=True)
 axes[0].step(times,[s['stimulus'] for s in samples],where='post',color='#d47b20',label='Actual input');axes[0].set_ylabel('Actual native input');axes[0].legend()
 for ax in axes[1:]:
  ax.plot(times,potential,label='Decoded actual LT potential');ax.axhline(threshold,color='green',linestyle='--',label='Actual scalar threshold')
  for spike in observation['spike_times']:ax.axvline(spike,color='purple',linestyle=':',label='Actual spike' if spike==observation['spike_times'][0] else None)
  ax.set_ylabel('Native model units');ax.legend()
 axes[1].set_title('Full recorded range including reset')
 axes[2].set_ylim(0,max(threshold,max(potential))*1.12);axes[2].set_title('Positive range detail: negative reset values outside this panel; full range above')
 axes[-1].set_xlabel('Actual native time [s]');fig.suptitle(model+' | Data4-restored legacy migration target | SI units unverified');fig.tight_layout();image=out/(model+'-target-LT-detail.png');fig.savefig(image);plt.close(fig)
 images.append(file_record(image));bindings.append(dict(model=model,trial=file_record(trial),container=file_record(trial.parent/'recording.nmrec'),threshold=threshold,peak=max(potential),spike_times=observation['spike_times']))
assert file_record(inputs/'result.json')==q['input_result']
(out/'result.json').write_text(json.dumps(dict(execution='completed',images=images,bindings=bindings,plotting_runtime=plotting_runtime(),native_execution=False,scientific_verdict=None,full_R1_R4_acceptance=False),indent=2),encoding='utf-8')

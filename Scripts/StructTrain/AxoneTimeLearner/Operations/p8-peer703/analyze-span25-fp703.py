"""Post-hoc descriptive event analysis of accepted525/527; no model replay."""
import csv
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer703-source-01'
OUT=D/'Reviews/p8-span25-FP703-scientific-01'
ACCEPTED=D/'Reviews/p8-whole-Evaluation527-reading-01'
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('fp703_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_span25_false_positive_descriptive_reading' and P['Native_allowed'] is
    P['models_allowed'] is P['threshold_change_allowed'] is False,'read_only_descriptive_analysis')
ctx=support.PeerControl(703,Path(__file__),P,source_files=6)
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-evaluation525527/'
PLOT_PYTHON=Path(r'C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe')


def render(directory):
    os.environ['MPLCONFIGDIR']=str(directory/'renderer-cache')
    import matplotlib
    support.need(matplotlib.__version__=='3.10.7','existing_qualified_renderer_version')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    cases=support.read(directory/'events.json')['cases']
    fig,axes=plt.subplots(4,2,figsize=(12,11),sharex=True,gridspec_kw={'width_ratios':[1.25,1]})
    for n,case in enumerate(cases):
        left,right=axes[n];rows=[case['source_events'],*case['terminal_events'],case['neuron_events']]
        for y,events in enumerate(rows):
            ticks=[v['onset_tick']/20 for v in events]
            left.vlines(ticks,y-.3,y+.3,color=('#2467a6' if y==0 else '#b54834' if y==5 else '#303030'),linewidth=1.6)
        left.set_yticks(range(6),['Source','Terminal 1','Terminal 2','Terminal 3','Terminal 4','Neuron'])
        left.set_ylim(5.6,-.6);left.set_title(case['sample_id']+'  ('+case['classification']+')',fontsize=10)
        right.plot(case['plot_time_ms'],case['plot_lt_potential'],color='#2467a6',lw=1.3)
        right.axhline(case['threshold'],color='#b54834',ls='--',lw=1,label='Frozen threshold')
        right.set_ylabel('LT potential (model units)');right.grid(alpha=.2)
        for ax in (left,right):ax.set_xlim(0,80)
    axes[0,1].legend(loc='upper right',fontsize=8)
    axes[-1,0].set_xlabel('Time from window start (ms)');axes[-1,1].set_xlabel('Time from window start (ms)')
    fig.suptitle('P8 managed R01, 25 ms: target, two false positives, first true negative',fontsize=12)
    fig.tight_layout(rect=(0,0,1,.97))
    for extension in ('png','svg','pdf'):fig.savefig(directory/'Figures'/('events-and-response.'+extension),dpi=220)
    plt.close(fig)
    support.save(directory/'renderer.json',dict(python=sys.version,executable=sys.executable,
        matplotlib=matplotlib.__version__,backend=matplotlib.get_backend(),models_executed=False))


def worker():
    value=dict(complete=False,Native_executed=False,models_executed=False,new_reservations_created=False,
        threshold_changed=False,scientific_experiment_repeated=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False);(OUT/'Figures').mkdir();(OUT/'Tables').mkdir();(OUT/'Sources').mkdir()
        for name in ('verification.json','owner.json','independent-reading.json','closed-provenance.json'):
            path=ACCEPTED/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),'exact_accepted527_source')
        accepted=support.read(ACCEPTED/'verification.json')
        support.need(accepted['complete'] is accepted['all_Evaluation_windows_and_native_frames_independently_read'] is True and
            accepted['windows']==266 and accepted['all_dense_scalars']==119703990 and
            support.natural(support.read(ACCEPTED/'owner.json')),'actual_complete527_reading')
        old_path=C/'p8-reading527-source-01/read-whole-frozen-evaluation527.py'
        support.need(old_path.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-reading527/read-whole-frozen-evaluation527.py'),
            'unchanged_qualified527_provenance_reader')
        old=support.load('fp703_original527',old_path)
        _,policy,parent,context=old.declaration()
        condition,old522,old_context,before=old.provenance(policy,parent,context)
        module=old.reader_context();retained=old_context[5];request=old_context[9]
        def exact_input(key):
            row=condition['input_records'][key];path=retained.OLD_INPUTS/row['workspace_path']
            support.need(support.record(path)=={k:row[k] for k in ('bytes','sha256')},'exact_original_panel_input')
            return path.read_bytes()
        source=request.strict(exact_input('evaluation'));request.evaluation.validate(source,exact_input('panel'),exact_input('corpus'))
        freeze=support.read(old522.CAL/'evaluation-freeze.json');all_rows=support.read(ACCEPTED/'independent-reading.json')['rows']['R01']
        selected=[0,19,59,1];expected_labels=['TP','FP','FP','TN'];cases=[]
        study=module.Study(old.WINDOW);store=old.WINDOW.parent/'P8ScientificEvaluationStore'
        for ordinal,classification in zip(selected,expected_labels):
            entry=study.json('IndependentTest_'+str(ordinal)+'.json')
            requests=module.requests(source,freeze,'IndependentTest',ordinal)
            audit=module.audit_window(store,entry['window_reference'],requests=requests,phase='IndependentTest',ordinal=ordinal)
            support.need(audit['calibration_loadable'] is True,'actual_full_saved_physical_window')
            packet=module.values(store,entry['window_reference'])
            checked=module.evaluate_window(study.root,entry,packet,source,freeze,'IndependentTest',ordinal)
            accepted_row=next(r for r in all_rows if r['phase']=='IndependentTest' and r['ordinal']==ordinal)
            support.need(checked['rows']==[accepted_row] and accepted_row['classification']==classification,
                         'selected_window_matches_full_independent527_result')
            physical=packet[1]['physical'];native=packet[1]['native'];frames=native['samples']
            plot=frames[:1601]
            cases.append(dict(sample_id=accepted_row['sample_id'],ordinal=ordinal,classification=classification,
                threshold=accepted_row['threshold'],source_events=packet[0]['source_events'],
                terminal_events=physical['terminal_events'],neuron_events=physical['neuron_events'],
                native_spike_onset_ticks=accepted_row['native_spike_onset_ticks'],
                source_ticks=source['phases'][0]['trials'][ordinal]['source_ticks'],
                plot_time_ms=[n/20 for n in range(len(plot))],plot_lt_potential=[v['lt_potential'] for v in plot],
                full_window_samples=len(frames),full_window_seconds=1.5,
                displayed_time_range_ms=[0,80],all_dense_scalars_rechecked=checked['scalars']))
        _,_,_,after=old.provenance(policy,parent,context)
        support.need(after==before,'full_sealed_provenance_unchanged_after_selected_reading')
        support.save(OUT/'events.json',dict(complete=True,cases=cases,selection='post_hoc_two_FP_target_and_first_TN',
            causal_mechanism_established=False,models_executed=False,potential_units='arbitrary_model_units'))
        with (OUT/'Tables/event-onsets.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['sample_id','classification','stream','onset_ticks'])
            for case in cases:
                for label,events in [('source',case['source_events']),*[(f'terminal{i+1}',v) for i,v in enumerate(case['terminal_events'])],('neuron',case['neuron_events'])]:
                    writer.writerow([case['sample_id'],case['classification'],label,';'.join(str(v['onset_tick']) for v in events)])
        done=subprocess.run([str(PLOT_PYTHON),'-B',str(ctx.entry),'--render',str(OUT)],capture_output=True,timeout=180,
            creationflags=0x08000000)
        support.need(done.returncode==0 and len(done.stdout)+len(done.stderr)<65536,
                     'existing_renderer_completed_without_model_execution:'+done.stderr.decode(errors='replace')[-2000:])
        for name in ('verification.json','owner.json','closed-provenance.json'):
            (OUT/'Sources'/name).write_bytes((ACCEPTED/name).read_bytes())
        report='''# P8, 25 мс: описательный разбор двух ложноположительных ответов

Использованы сохранённые результаты принятой оценки 525/527. Новых запусков
модели нет. Цель, оба найденных FP и первый TN выбраны после получения
результатов. Каждое выбранное окно 1,5 с повторно проверено целиком по
физическим состояниям, нативным кадрам и плотной трассе; на рисунке показаны
только первые 0–80 мс. Замороженный порог не менялся. Потенциалы — в условных
единицах модели.

Первый FP сопровождается пятью терминальными событиями на каждом пути,
второй — четырьмя. Лишние события не объясняют оба FP. Растр событий и
потенциал низкопороговой зоны описывают эти случаи, но не устанавливают
причину и универсальную вероятность ошибки. Первый TN — иллюстративный
контроль, а не статистически подобранный аналог. Точные такты и выборка
сохранены в events.json и Tables/event-onsets.csv. Исходный результат всей
панели остаётся TP=1, FP=2, FN=0, TN=254.

![События и отклик](Figures/events-and-response.png)
'''
        (OUT/'Report.md').write_text(report,encoding='utf-8')
        from p8_peer_closed_transport import inventory
        files,total=inventory(OUT,32*1024**2,200)
        support.save(OUT/'manifest.json',dict(kind='axone_scientific_descriptive_report',schema_version=1,
            destination=r'E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-12-P8-span25-FP-analysis',
            producer_root=own['root_commit'],producer_bin=own['bin_commit'],files=files,
            models_executed=False,new_experiments=False,causal_mechanism_established=False))
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            selected_ordinals=selected,all_four_selected_windows_rechecked=True,report=str(OUT),
            report_manifest=support.ref(OUT/'manifest.json'),output_bytes=total,original_provenance_unchanged=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--render':render(Path(sys.argv[2]))
    else:raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

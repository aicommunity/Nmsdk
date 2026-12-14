"""Finite post-hoc full-window analysis of FP, target and nearest input TN."""
import csv
import os
from pathlib import Path
import subprocess
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer752-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_saved_FP_timing752' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','threshold_change_allowed','new_claims_allowed')) and
    P['maximum_selected_windows']==9 and P['TN_neighbors_per_FP']==3,'finite752_saved_data_scope')
ctx=support.PeerControl(752,Path(__file__),P,source_files=6)
OUT=D/'Reviews/p8-fp-timing752-scientific-01';ACCEPTED=D/'Reviews/p8-whole-Evaluation527-reading-01'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-evaluation525527/'
PLOT_PYTHON=Path(r'C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe')

def render(directory):
    os.environ['MPLCONFIGDIR']=str(directory/'renderer-cache')
    import matplotlib
    support.need(matplotlib.__version__=='3.10.7','qualified_renderer')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9})
    summary=support.read(directory/'summary.json');cases=[support.read(directory/'Cases'/name) for name in summary['case_files']]
    for kind in ('potential','events'):
        fig,axes=plt.subplots(3,3,figsize=(15,11),squeeze=False)
        for ax,case in zip(axes.flat,cases):
            if kind=='potential':
                plot=case['plot'];times=[r['tick']/20 for r in plot]
                ax.plot(times,[r['lt_input'] for r in plot],color='#4477aa',lw=.8,label='Вход LT-зоны')
                ax.plot(times,[r['lt_potential'] for r in plot],color='#bb4444',lw=1.2,label='Потенциал LT-зоны')
                ax.axhline(case['threshold'],color='#222222',ls='--',lw=.9,label='Фиксированный порог')
                ax.set_ylabel('Условные единицы');ax.grid(alpha=.2)
                if case['first_response_tick'] is not None:ax.axvline(case['first_response_tick']/20,color='#228833',ls=':',lw=1)
            else:
                for n,events in enumerate([case['source_events'],*case['terminal_events']]):
                    ax.vlines([e['onset_tick']/20 for e in events],n-.3,n+.3,color=('#4477aa' if n==0 else '#555555'))
                ax.set_yticks(range(5),['Источник','Терминал1','Терминал2','Терминал3','Терминал4']);ax.set_ylim(4.6,-.6)
            ax.set_xlim(0,80);ax.set_xlabel('Время от начала окна, мс')
            ax.set_title(case['sample_id']+'\n'+case['classification']+'; ordinal '+str(case['ordinal']),fontsize=8)
        for ax in list(axes.flat)[len(cases):]:ax.set_visible(False)
        if kind=='potential':axes.flat[0].legend(fontsize=7)
        fig.suptitle('Цель, два FP и ближайшие TN по входным интервалам; выбор после Test')
        fig.tight_layout(rect=(0,0,1,.96))
        for extension in ('png','svg','pdf'):fig.savefig(directory/'Figures'/(kind+'.'+extension),dpi=180)
        plt.close(fig)

def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,threshold_changed=False,
        new_claims_created=False,causal_mechanism_established=False,full_audit_complete=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        for name in ('Cases','Tables','Figures','Sources'):(OUT/name).mkdir()
        input_records={}
        for name in ('verification.json','owner.json','independent-reading.json','closed-provenance.json'):
            path=ACCEPTED/name;input_records[name]=support.record(path)
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),'exact_accepted527_'+name)
            (OUT/'Sources'/name).write_bytes(path.read_bytes())
        accepted=support.read(ACCEPTED/'verification.json')
        support.need(support.natural(support.read(ACCEPTED/'owner.json')) and accepted['complete'] is
            accepted['all_Evaluation_windows_and_native_frames_independently_read'] is True,'full_closed527')
        old_path=OWN/'read-whole-frozen-evaluation527.py'
        support.need(old_path.read_bytes()==(C/'p8-reading527-source-01'/old_path.name).read_bytes(),'unchanged_original527_reader')
        old=support.load('FP752_original527',old_path);_,policy,parent,context=old.declaration()
        condition,old522,old_context,before=old.provenance(policy,parent,context)
        module=old.reader_context();retained=old_context[5];request=old_context[9]
        def exact_input(key):
            row=condition['input_records'][key];path=retained.OLD_INPUTS/row['workspace_path']
            support.need(support.record(path)=={k:row[k] for k in ('bytes','sha256')},'exact_original_panel_input');return path.read_bytes()
        source=request.strict(exact_input('evaluation'));request.evaluation.validate(source,exact_input('panel'),exact_input('corpus'))
        freeze=support.read(old522.CAL/'evaluation-freeze.json');all_rows=support.read(ACCEPTED/'independent-reading.json')['rows']['R01']
        rows=[r for r in all_rows if r['phase']=='IndependentTest'];trials=source['phases'][0]['trials']
        feature=support.load('FP752_saved_features',OWN/'p8_saved_fp_features.py');selected=feature.selection(trials,rows)
        support.save(OUT/'selection.json',selected)
        study=module.Study(old.WINDOW);store=old.WINDOW.parent/'P8ScientificEvaluationStore';cases=[];files=[];total_scalars=0
        for ordinal in selected['selected_ordinals']:
            entry=study.json('IndependentTest_'+str(ordinal)+'.json');requests=module.requests(source,freeze,'IndependentTest',ordinal)
            audit=module.audit_window(store,entry['window_reference'],requests=requests,phase='IndependentTest',ordinal=ordinal)
            support.need(audit['calibration_loadable'] is True,'full_saved_window_loadable')
            packet=module.values(store,entry['window_reference'])
            checked=module.evaluate_window(study.root,entry,packet,source,freeze,'IndependentTest',ordinal)
            support.need(checked['rows']==[rows[ordinal]],'same_full_independent527_row')
            case=feature.features(study.root,entry,packet,rows[ordinal]['threshold'])
            case.update(ordinal=ordinal,sample_id=rows[ordinal]['sample_id'],classification=rows[ordinal]['classification'],
                source_ticks=trials[ordinal]['source_ticks'],source_ISI_s=trials[ordinal]['isi_s'],
                source_interval_ticks=feature.intervals(trials[ordinal]),all_dense_and_native_scalars_rechecked=checked['scalars'])
            name='ordinal'+str(ordinal)+'.json';support.save(OUT/'Cases'/name,case);files.append(name)
            cases.append({k:v for k,v in case.items() if k not in ('plot','actual_zone_node','terminal_events','source_events','framed_verification')})
            total_scalars+=checked['scalars']
            del packet
        _,_,_,after=old.provenance(policy,parent,context)
        support.need(after==before and all(support.record(ACCEPTED/name)==record for name,record in input_records.items()),'all_original_provenance_unchanged')
        summary=dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],selection=selected,
            cases=cases,case_files=files,selected_windows=len(cases),dense_scalars_rechecked=total_scalars,
            original_266_window_reader_replayed=False,models_executed=False,threshold_changed=False,
            causal_mechanism_established=False,all_selected_windows_fully_reread=True,potential_units='arbitrary_model_units')
        support.save(OUT/'summary.json',summary)
        with (OUT/'Tables/response-features.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            columns=['ordinal','sample_id','classification','source_interval_ticks','peak_potential','peak_minus_threshold',
                'first_threshold_crossing_tick','first_response_tick','minimum_four_path_onset_span_ticks',
                'max_simultaneous_high_terminal_paths','recurrence_checked','one_step_recurrence_max_abs_error']
            writer=csv.writer(stream);writer.writerow(columns)
            for case in cases:writer.writerow([case[k] for k in columns])
        with (OUT/'Tables/terminal-events.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['ordinal','sample_id','path','onset_tick','end_tick','peak','right_censored'])
            for name in files:
                case=support.read(OUT/'Cases'/name)
                for path,events in enumerate(case['terminal_events']):
                    for event in events:writer.writerow([case['ordinal'],case['sample_id'],path+1,*[event[k] for k in ('onset_tick','end_tick','peak','right_censored')]])
        done=subprocess.run([str(PLOT_PYTHON),'-B',str(ctx.entry),'--render',str(OUT)],capture_output=True,timeout=180,
            creationflags=0x08000000)
        support.need(done.returncode==0 and len(done.stdout)+len(done.stderr)<65536,
            'renderer:'+done.stderr.decode(errors='replace')[-2000:])
        lines=['# P8, 25 мс: временная структура двух ложных ответов','',
            '## Модель и метод анализа','',
            'Один поток из M=4 импульсов проводится по четырём аксонным путям к одному получателю. '
            'Исходная модель, параметры и порог после Cal сохранены. Анализ использует только записанные окна; '
            'новых предъявлений модели и обучения нет. Потенциалы и порог даны в условных единицах.', '',
            'Выбраны цель, оба FP и по три ближайших TN к каждому FP по сумме модулей различий трёх '
            'межимпульсных интервалов в тактах. При равенстве расстояний используется ordinal. '
            'Это выбор после Test, а не случайная выборка и не новая независимая проверка. '
            'Для каждого выбранного окна полностью прочитаны1,5с,30001тактов; рисунки показывают0–80мс.', '',
            '## Измеренные признаки','',
            '| ordinal | Класс | Интервалы, такты | Пик минус порог, у.е. | Первое пересечение, такт | Ответ, такт | Минимальный размах4путей, такты |',
            '|---:|---|---|---:|---:|---:|---:|']
        for case in cases:lines.append('| '+str(case['ordinal'])+' | '+case['classification']+' | '+
            ', '.join(map(str,case['source_interval_ticks']))+' | '+format(case['peak_minus_threshold'],'.9g')+' | '+
            str(case['first_threshold_crossing_tick'])+' | '+str(case['first_response_tick'])+' | '+
            str(case['minimum_four_path_onset_span_ticks'])+' |')
        lines += ['', 'Совпадение source_ticks FP с целью: '+str(selected['FP_source_ticks_equal_target'])+'. '
            'Полный список совпадений дискретизированных источников дан в selection.json. '
            'Проверка совпадений сделана для всех257входов, а не только для показанных окон.', '',
            'Минимальный размах вычисляется по всем комбинациям одного фактического фронта с каждого пути. '
            'Он служит только описанию временного сближения. Ни одно событие не удалено, распределения импульсов '
            'по номерам и изменения маршрутизации нет. Совпадение количества событий не доказывает равенство их формы.', '',
            'Для фактически включённых интеграции и стабилизации проверен однократный баланс '
            'V[n]=V[n−1]+(I[n]−V[n−1])/(τf), где I[n] равен минус фиксированному порогу при активном '
            'предыдущем выходе LT-зоны и записанному входу LT-зоны в остальных случаях. Это проверка '
            'записанной динамики по исходнику NPulseLTZone, а не новое вычисление всей модели. '
            'Включённые флаги,τи невязки приведены в Cases и таблицеCSV.', '',
            'Пик в окне со спайком относится к динамике с обратной связью генерации и не является '
            'контрфактическим пиком при другом пороге. По нему нельзя без нового опыта подбирать порог '
            'или обещать устранение FP. Сам факт пересечения объясняет генерацию выхода на уровне '
            'порогового механизма; причинность конкретной формы входа требует отдельного контраста.', '',
            '![Вход и потенциал LT-зоны](Figures/potential.png)','',
            'Синяя линия — записанный суммарный вход LT-зоны, красная — потенциал после её динамики; '
            'штриховая линия — неизменённый порог. Вертикальная зелёная линия отмечает первый ответ получателя.', '',
            '![События всех путей](Figures/events.png)','',
            'На растре сохранены все исходные и терминальные фронты. Каждая панель относится к тому же '
            'окну, что и соответствующий график потенциала.', '',
            '## Область вывода','',
            'Два FP сами по себе не доказывают непригодность метода. Этот разбор исследует механизм '
            'конкретных ответов; универсальная вероятность ошибки и гарантированные100% не заявляются. '
            'Исходный строгий Test-критерий и полный результат TP1/FP2/FN0/TN254 сохранены.', '',
            'Настройка по этому Test запрещена в качестве независимого подтверждения: для изменённой '
            'версии он является разведочным. Отдельно требуется проверить механизм4→5в аксонном '
            'сегменте; временная ассоциация здесь не заменяет такого контраста.']
        (OUT/'Report.ru.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
        members=[dict(name=path.relative_to(OUT).as_posix(),**support.record(path)) for path in sorted(OUT.rglob('*')) if path.is_file()]
        support.need(sum(row['bytes'] for row in members)<32*1024**2 and len(members)<100,'bounded_report_output')
        support.save(OUT/'manifest.json',dict(kind='axone_P8_saved_FP_timing752_report',files=members,
            destination=r'E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-12-P8-FP-timing752',
            models_executed=False,threshold_changed=False))
        value.update(complete=True,selected_ordinals=selected['selected_ordinals'],dense_scalars_rechecked=total_scalars,
            all_selected_windows_fully_reread=True,original_provenance_unchanged=True,manifest=support.ref(OUT/'manifest.json'))
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--render':render(Path(sys.argv[2]))
    else:raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

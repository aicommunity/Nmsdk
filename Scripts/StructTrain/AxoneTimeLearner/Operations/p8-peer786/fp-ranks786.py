"""Compare temporal precedence and ranks using verified 752 records."""
from pathlib import Path
import os, subprocess
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer786-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_saved_FP_order786' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','threshold_change_allowed')),'read_only786')
ctx=support.PeerControl(786,Path(__file__),P,source_files=4)
SOURCE=D/'Reviews/p8-fp-timing752-scientific-01';OUT=D/'Reviews/p8-fp-order786-scientific-01'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-closed752/'

def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,threshold_changed=False,
        original752_outputs_modified=False,causal_mechanism_established=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        controller=C/'p8-peer752-aqua3060-01'
        for name in ('verification.json','owner.json'):
            support.need((controller/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),'exact_closed752_'+name)
        checked=support.read(controller/'verification.json')
        support.need(support.natural(support.read(controller/'owner.json')) and checked['complete'] is
            checked['all_selected_windows_fully_reread'] is True and checked['dense_scalars_rechecked']==4050135,'actual_closed_full9window752')
        manifest=SOURCE/'manifest.json';record={k:checked['manifest'][k] for k in ('bytes','sha256')}
        support.need(support.record(manifest)==record,'exact752_manifest')
        inventory=support.read(manifest)['files'];support.need(0<len(inventory)<100 and
            sum(row['bytes'] for row in inventory)<=P['maximum_output_bytes'],'bounded_report_inventory')
        for row in inventory:
            relative=Path(row['name']);support.need(not relative.is_absolute() and '..' not in relative.parts and ':' not in row['name'],'safe_report_relative_name')
            source=SOURCE/relative;support.need(support.record(source)=={k:row[k] for k in ('bytes','sha256')},'exact752_member')

        summary=support.read(SOURCE/'summary.json');cases=[support.read(SOURCE/'Cases'/name) for name in summary['case_files']]
        support.need(len(cases)==9 and all(case['recurrence_checked'] is False for case in cases),'formula_was_not_applied_to_receiver')
        import itertools, csv
        rows=[]
        support.need([c['ordinal'] for c in cases]==[0,19,59,159,62,66,86,117,95],'fixed_panel')
        for c in cases:
            paths=[[e['onset_tick'] for e in events] for events in c['terminal_events']]
            support.need(len(paths)==4 and all(len(p)>=4 and sorted(set(p))==p for p in paths),'ordered_paths')
            def key(q):return (max(q)-min(q),max(q),q)
            q=min(itertools.product(*paths),key=key)
            ranks=[p.index(t)+1 for p,t in zip(paths,q)]
            ref=tuple(p[i] for i,p in enumerate(paths))
            support.need(list(q)==c['minimum_quartet_onset_ticks'] and key(q)[0]==c['minimum_four_path_onset_span_ticks'],'752_minimum')
            # Independent scan of left edges, keeping first available onset per path.
            sweep=[]
            for t in sorted(set(itertools.chain(*paths))):
                candidate=tuple(next((v for v in p if v>=t),None) for p in paths)
                if None not in candidate:sweep.append(candidate)
            support.need(min(sweep,key=key)==q,'independent_minimum')
            r=c['first_response_tick'];plot=c['plot']
            support.need([x['tick'] for x in plot]==list(range(1601)),'plot_range')
            margin=[x['lt_potential']-c['threshold'] for x in plot]
            cross=next((i for i,v in enumerate(margin) if v>=0),None)
            support.need(cross==c['first_threshold_crossing_tick']==r and c['native_neuron_onset_ticks']==([] if r is None else [r]),'observed_response')
            if r is not None:
                support.need(0<max(q)<r and margin[r-1]<0<=margin[r],'precedence')
            rows.append(dict(ordinal=c['ordinal'],label=c['classification'],onsets=paths,
                closest_ticks=list(q),ranks=ranks,span_ticks=key(q)[0],ordered_ticks=list(ref),ordered_span_ticks=key(ref)[0],
                response_tick=r,last_to_response_ticks=None if r is None else r-max(q),
                fifth_minus_response_ticks=None if r is None else [p[4]-r if len(p)>4 else None for p in paths],
                threshold=c['threshold'],margin_before=None if r is None else margin[r-1],
                margin_at_response=None if r is None else margin[r],peak_minus_threshold=c['peak_minus_threshold']))
        support.need(all(c['threshold']==rows[0]['threshold'] for c in rows),'frozen')
        support.save(OUT/'Results.json',dict(rows=rows,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            post_hoc=True,frequency_hz=20000,source752=checked['manifest'],threshold_changed=False,models_executed=False))
        (OUT/'Tables').mkdir();(OUT/'Figures').mkdir()
        with (OUT/'Tables/ranks.csv').open('x',encoding='utf-8-sig',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
        done=subprocess.run([r'C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe','-B',str(ctx.entry),'--plot'],
            capture_output=True,timeout=150,creationflags=0x08000000)
        support.need(done.returncode==0,done.stderr[:1024].decode(errors='replace'))
        intro="""# Какие фронты предшествовали двум ложным ответам

Управляемое обучение, один получатель, четыре импульса, 25 мс, 20 кГц.
По записям 752 разобраны цель, два ложных ответа и те же шесть правильно отклонённых примеров.
Для каждого ошибочного ответа после Test выбраны три ближайших отрицательных примера по сумме модулей разностей трёх входных интервалов. Это описательная выборка.

В каждом окне рассмотрены все сочетания по одному фронту с каждого окончания.
Сначала минимизировали размах тактов, при равенстве выбирали более ранний последний фронт и затем лексикографически первую четвёрку. Второй расчёт прошёл по всем возможным левым границам интервала.
Для сравнения отдельно измерен размах при фиксированных порядковых номерах 1, 2, 3, 4.
Номер обозначает место события на данном окончании. Проследить по нему происхождение импульса при нарушенном проведении нельзя.
Ни один сигнал в модели не удаляли. Во всех сравнениях сохранён исходный порог.

| Проба | Номера на путях 1–4 | Такты ближайших фронтов | Размах, такты | Размах для 1–2–3–4, такты | Ответ, такт |
|---|---|---|---:|---:|---:|
"""
        for row in rows:
            intro+=f"| {row['label']} {row['ordinal']} | {', '.join(map(str,row['ranks']))} | {', '.join(map(str,row['closest_ticks']))} | {row['span_ticks']} | {row['ordered_span_ticks']} | {row['response_tick'] or '—'} |\n"
        intro+="""
На рисунке показаны все фронты на четырёх окончаниях в окрестности ответа. Цветом выделена ближайшая четвёрка, цифрой указан номер фронта на своём пути. Вертикальная линия показывает начало единственного ответа получателя.

![Фронты и ответ](Figures/precedence.png)

"""
        for row in rows[:3]:
            intro+=f"**{row['label']} {row['ordinal']}.** От последнего фронта четвёрки до ответа прошло {row['last_to_response_ticks']} тактов. Разность потенциала и порога за такт до ответа и в момент ответа составила {row['margin_before']:.9g} и {row['margin_at_response']:.9g} у.е. соответственно.\n\n"
        fp=rows[1]
        support.need(fp['ranks']==[1,3,4,5] and fp['fifth_minus_response_ticks']==[531,114,44,-23] and
                     rows[2]['ranks']==rows[0]['ranks']==[1,2,3,4],'report_evidence')
        intro+="""У FP19 только пятый фронт четвёртого пути предшествовал ответу, на 23 такта (1,15 мс). На первых трёх путях пятые фронты появились через 531, 114 и 44 такта после ответа. Эти три поздних фронта не могли вызвать уже состоявшийся ответ. На четвёртом пути временная последовательность допускает вклад пятого фронта. Его необходимость не проверялась вмешательством.

У FP59 ближайшие фронты имеют тот же порядок, что у цели. Здесь получатель достиг порога при четырёх событиях на каждом пути. Устранение механизма появления пятого события само по себе не даёт оснований ожидать исправления обеих ошибок.

Размах характеризует время фронтов. Он не измеряет суммарный ток, длительность перекрытия импульсов или вклад отдельного пути. Числа превышения в момент ответа следует отличать от максимума за окно. Для проверки границы использованы записанные отсчёты 0–80 мс, а времена первого пересечения и ответа сверены с результатами полного окна 752. Полные списки фронтов и измерения приведены в Results.json и Tables/ranks.csv. Входные записи находятся в соседнем выпуске 2026-12-12-P8-FP-timing752, файлы Cases/ordinal*.json.
"""
        (OUT/'Report.ru.md').write_text(intro,encoding='utf-8')
        support.need(support.record(manifest)==record and all(support.record(SOURCE/row['name'])==
            {k:row[k] for k in ('bytes','sha256')} for row in inventory),'unchanged_sources')
        members={p.relative_to(OUT).as_posix():support.record(p) for p in OUT.rglob('*') if p.is_file()}
        support.need(sum(v['bytes'] for v in members.values())<=P['maximum_output_bytes'],'bounded_output')
        support.save(OUT/'manifest.json',dict(kind='axone_fp_order786',files=members,models_executed=False,
            threshold_changed=False,destination=r'E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-12-P8-FP-order786'))
        value.update(complete=True,manifest=support.ref(OUT/'manifest.json'),source752_unchanged=True,checked=9)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1

def plot():
    os.environ['MPLCONFIGDIR']=str(ctx.out/'mpl786')
    import matplotlib
    support.need(matplotlib.__version__=='3.10.7','renderer')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(3,1,figsize=(8,5.6),sharex=True)
    for ax,row,title in zip(axes,support.read(OUT/'Results.json')['rows'],['Цель','Ложный ответ 19','Ложный ответ 59']):
        for i,path in enumerate(row['onsets']):
            for j,t in enumerate(path):
                if not 645<=t<=710:continue
                color='#006a73' if row['closest_ticks'][i]==t else '#555555'
                ax.vlines(t,i-.31,i+.31,color=color,lw=3)
                ax.text(t+1.1,i,str(j+1),va='center',color=color,fontsize=10)
        r=row['response_tick']
        ax.axvline(r,color='#aa4422',lw=1.5,ls='--')
        ax.text(r+1,1.55,'Ответ\n'+str(r),va='center',color='#903119')
        ax.set(yticks=range(4),yticklabels=['Путь 1','Путь 2','Путь 3','Путь 4'],ylim=(3.55,-.55),xlim=(645,710))
        ax.set_title(title,loc='left',fontsize=11,fontweight='bold')
        ax.grid(axis='x',alpha=.2)
        ax.spines[['right','top']].set_visible(False)
    axes[-1].set_xlabel('Такт от начала окна (один такт — 0,05 мс)')
    fig.tight_layout()
    for ext in ('png','svg','pdf'):fig.savefig(OUT/'Figures'/('precedence.'+ext),dpi=160)
    plt.close(fig)


if __name__=='__main__':
    if sys.argv[1:]==['--plot']:plot()
    else:raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

"""Russian scientific figures from recorded trial samples, without new scoring.

The source manifest binds every observation to an archived primary and its exact
file bytes. Classification and training outcomes remain those of the referenced
experiment; this renderer never manufactures an evaluation verdict.
"""
import argparse
import hashlib
import html
import json
import math
import os
from pathlib import Path
import sys
import textwrap
from urllib.parse import quote


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _decision_threshold(axis, value):
    """Keep the real threshold without making a signal zoom unreadable."""
    axis.axhline(value, color='#397438', linestyle='--', linewidth=1)


def _checked_heading(figure, lines, height):
    """Keep the complete scientific title inside the exported image."""
    title = figure.suptitle('\n'.join(lines), fontsize=11, y=1-.04/height)
    figure.canvas.draw()
    extent = title.get_window_extent(figure.canvas.get_renderer())
    bounds = figure.bbox
    if extent.x0 < bounds.x0 or extent.x1 > bounds.x1 or extent.y0 < bounds.y0 or extent.y1 > bounds.y1:
        raise ValueError('Scientific figure heading exceeds the image bounds')


def _checked_axis_canvas(figure, axes):
    """Check actual drawn decorations before exporting a fixed-size canvas."""
    figure.canvas.draw()
    renderer = figure.canvas.get_renderer()
    canvas = figure.bbox
    for axis in axes:
        extent = axis.get_tightbbox(renderer)
        if (extent is None or not all(math.isfinite(v) for v in extent.extents)
                or extent.x0 < canvas.x0 or extent.x1 > canvas.x1
                or extent.y0 < canvas.y0 or extent.y1 > canvas.y1):
            raise ValueError('Scientific figure axis decorations exceed the image bounds')


def physical_trial_title(observation):
    """Name the reset and measured intervals, preserving clock quantization."""
    from ..native_evidence import number, require
    labels={'target':'Целевой паттерн','foil':'Отвлекающий паттерн'}
    policies={'reset_per_trial':'сброс динамики',
              'preserve_neuron_dynamics':'сохранение динамики'}
    label=observation['label'];policy=observation['reset_policy']
    require(label in labels and policy in policies,'known_measured_figure_condition_required')
    declared=observation['pattern_isi'];events=observation.get('stimulus_times')
    require(type(declared) is list and bool(declared) and type(events) is list and
        len(events)==len(declared),'measured_figure_actual_stimulus_inventory_required')
    times=[number(t) for t in events]
    require(all(b>=a for a,b in zip(times,times[1:])),'measured_figure_stimulus_order_required')
    values='; '.join(format((b-a)*1000,'.8g') for a,b in zip(times,times[1:]))
    return labels[label]+' · '+policies[policy]+' · '+('фактические интервалы '+values+' мс' if values else 'один импульс')


def response_label(response, stimulus_times, spike_times):
    """Describe a trial classification without hiding pre-completion events."""
    from ..native_evidence import after, require
    labels={'TP':'Целевой ответ в заданном окне','FP':'Ложное срабатывание',
            'TN':'Правильное отклонение','FN':'Пропуск целевого паттерна'}
    require(response in labels and bool(stimulus_times), 'figure_response_timing_required')
    if response == 'TP' and any(after(stimulus_times[-1],t) for t in spike_times):
        return 'Целевой ответ; есть преждевременный выход'
    return labels[response]


def _detail_heading(heading, threshold_note):
    # A wrapped physical title can occupy more than one line. Keep its full
    # interval inventory and the response label instead of slicing two lines.
    return ([line for line in heading if line != threshold_note] +
            ['Увеличение по зарегистрированным отсчётам'] +
            ([threshold_note] if threshold_note else []))


def _index(output, records, *, observation_root=None):
    from ..native_evidence import require
    output = Path(output).resolve(strict=True)
    root = Path(observation_root if observation_root is not None else output.parent).resolve(strict=True)
    sections=[];sources=[]
    for i,row in enumerate(records,1):
        positive=next(p['name'] for p in row['positive_full_view']['files'] if p['name'].endswith('.png'))
        positive_svg=next(p['name'] for p in row['positive_full_view']['files'] if p['name'].endswith('.svg'))
        complete=next(p['name'] for p in row['files'] if p['name'].endswith('.png'))
        stimuli='; '.join(format(v,'.8g') for v in row['relative_stimulus_times'])
        spikes=row['relative_spike_times']
        events=('Выходные импульсы зарегистрированы в моменты '+
                '; '.join(format(v,'.8g') for v in spikes)+' с и отмечены красным пунктиром.'
                if spikes else 'Выходные импульсы в полном окне не зарегистрированы.')
        pattern='целевой' if row['response'] in ('TP','FN') else 'отвлекающий'
        decision=row.get('channel_source','soma')=='lt_potential'
        recorded=('приведён зарегистрированный сигнал решения низкопороговой зоны' if decision else
                  'приведён записанный потенциал сомы' if row['soma_count']==1 else
                  'приведены записанные потенциалы участков сомы')
        curve=('Панели показывают один и тот же сигнал при разных масштабах; ' if decision else
               'Каждая панель соответствует регистрируемому участку; ')
        description=('На рисунке '+str(i)+' '+recorded+
            ' при предъявлении '+('целевого' if pattern=='целевой' else 'отвлекающего')+
            ' паттерна '+row['sample_id']+'. '+curve+
            'синяя кривая показывает зарегистрированную величину, оранжевые линии — фактические входные импульсы '+
            'в моменты '+stimuli+' с от первого зарегистрированного входа. '+events+' '+
            'Полное окно сохраняет поздние отклики; шкала положительного потенциала одинакова '+
            ('для сигнала решения' if decision else 'для одного участка')+
            ' во всех показанных паттернах этого примера.')
        declared='; '.join(format(v*1000,'.8g') for v in row['declared_pattern_isi_s'][1:])
        measured='; '.join(format(v*1000,'.8g') for v in row['recorded_interstimulus_intervals_s'])
        if measured:
            description+=' Заданные интервалы: '+declared+' мс; зарегистрированные интервалы: '+measured+' мс.'
        label=response_label(row['response'],row['relative_stimulus_times'],spikes)
        caption='Рисунок '+str(i)+' — '+label+' · '+row['sample_id']
        if spikes:
            delta=spikes[0]-row['relative_stimulus_times'][-1]
            relation=('через '+format(delta*1000,'.8g')+' мс после последнего входного импульса'
                      if delta>=0 else 'за '+format(-delta*1000,'.8g')+' мс до последнего входного импульса')
            analysis=('В полном окне зарегистрировано выходных импульсов: '+str(len(spikes))+
                      '. Первый отмечен в '+format(spikes[0],'.8g')+' с, '+relation+'. ')
        else:
            analysis=('Во всём записанном окне от '+format(row['relative_begin'],'.8g')+
                      ' до '+format(row['relative_end'],'.8g')+' с выходных импульсов нет. ')
        maximum_times=row['recorded_channel_maximum_times'] if decision else row['recorded_soma_maximum_times']
        maxima='; '.join(str(j+1)+': '+format(v,'.8g')+' с' for j,v in enumerate(maximum_times))
        if decision:
            analysis+=('Наибольшее записанное значение сигнала решения впервые достигнуто в '+
                format(maximum_times[0],'.8g')+' с от первого входного импульса. '+
                'Действующий порог '+format(row['decision_threshold'],'.10g')+
                (' находится вне масштаба отклика и подписан числом; зелёная линия видна в полном диапазоне. '
                 if row.get('threshold_clipped_in_positive_full_view') else
                 ' отмечен зелёной штриховой линией. '))
        elif row['soma_count']==1:
            analysis+=('Наибольший записанный потенциал сомы впервые достигнут в '+
                format(row['recorded_soma_maximum_times'][0],'.8g')+' с от первого входного импульса. ')
        else:
            analysis+=('Впервые наибольшие записанные потенциалы участков достигнуты в моменты '+maxima+
                       '. Времена отсчитаны от первого входного импульса. ')
        analysis+='Результат по принятому в опыте критерию: '+label.lower()+'.'
        if row['response']=='TP' and 'преждевременный' in label:
            analysis+=' Оконный целевой ответ сопровождается выходом до завершения паттерна; это отдельное ограничение временной избирательности.'
        image_alt='Сигнал решения с входными импульсами и действующим порогом' if decision else 'Потенциалы участков сомы с входными импульсами'
        native_detail=''
        if decision and row.get('native_event_detail'):
            link=next(p['name']for p in row['native_event_detail']['files']if p['name'].endswith('.png'))
            native_detail=('<details><summary>Увеличение по зарегистрированным отсчётам</summary>'+
                '<a href="'+link+'"><img src="'+link+'" alt="Сигнал решения и фактический вход на исходной временной сетке"></a></details>')
        sections.append('<section><h2>'+html.escape(row['title'])+'</h2><p>'+html.escape(description)+
            '</p><figure><a href="'+positive+'"><img src="'+positive+
            '" alt="'+image_alt+'"></a><figcaption>'+html.escape(caption)+
            '</figcaption></figure><p class="source">Источник измерений <a href="#source-'+str(i)+'">['+str(i)+']</a>.</p>'+
            '<p>'+html.escape(analysis)+'</p>'+
            '<p><a href="'+positive_svg+'">Векторный рисунок для увеличения</a>.</p>'+
            '<details><summary>Полная перезарядка и временное увеличение</summary><a href="'+complete+'"><img src="'+complete+
            '" alt="Полный диапазон потенциала и временное увеличение"></a></details>'+
            native_detail+'</section>')
        reference=row['source_observation'];relative=Path(reference['path'])
        require(not relative.is_absolute() and '..' not in relative.parts,
                'local_observation_path_required')
        observation=(root/relative).resolve(strict=True)
        require(observation.is_relative_to(root) and observation.is_file() and
                observation.stat().st_size==reference['bytes'] and
                _digest(observation)==reference['sha256'], 'figure_observation_bytes_changed')
        try:
            observation_href=quote(Path(os.path.relpath(observation,output)).as_posix(),safe='/')
        except ValueError:
            # Windows cannot make a relative path from a local drive to SMB.
            # Keep a checked viewer copy instead of a broken absolute file URL.
            import shutil
            copied=output/'observations'/(row['id']+'.json');copied.parent.mkdir(exist_ok=True)
            with observation.open('rb') as source, copied.open('xb') as target:
                shutil.copyfileobj(source,target)
            require(copied.stat().st_size==reference['bytes'] and _digest(copied)==reference['sha256'] and
                    _digest(observation)==reference['sha256'],'figure_viewer_copy_changed')
            row['viewer_observation_copy']=dict(path=copied.relative_to(output).as_posix(),
                bytes=copied.stat().st_size,sha256=_digest(copied))
            observation_href=quote(copied.relative_to(output).as_posix(),safe='/')
        source=('Данные опыта '+row['case_id']+'. Проба '+row['trial_id']+', паттерн '+row['sample_id']+
                '. Частота регистрации '+format(row['frequency_hz'],'.8g')+' Гц. Архив первичных данных: '+
                row['source_primary']['object']+'. SHA-256: '+row['source_primary']['sha256']+'. ')
        sources.append('<li id="source-'+str(i)+'">'+html.escape(source)+
                       '<a href="'+html.escape(observation_href,quote=True)+'">Исходное наблюдение</a>.</li>')
    text='''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Фактические реакции: временные графики</title><style>
body{max-width:1100px;margin:24px auto;padding:0 16px;font:17px/1.5 system-ui;color:#18222e}
h1{font-size:1.7em}h2{font-size:1.2em}section{border-top:1px solid #ccd;margin-top:32px;padding-top:12px}
figure{margin:12px 0}img{width:100%;height:auto}figcaption,.source{font-size:.9em}li{overflow-wrap:anywhere}
summary{cursor:pointer;padding:8px 0}a{color:#1558a2}@media print{details{display:block}section{break-inside:avoid}}
</style><h1>Временные графики фактических реакций</h1>
<p>Показаны сохранённые отсчёты без прореживания. Начало отсчёта времени — первый зарегистрированный входной импульс каждой пробы.
Масштаб потенциала одинаков для иллюстраций одного примера. Отдельный вид полного положительного отклика сохраняет поздние вершины;
полный диапазон с перезарядкой доступен ниже каждого рисунка.</p>
'''+''.join(sections)+'<h2>Список источников</h2><ol>'+''.join(sources)+\
        '</ol><p><a href="manifest.json">Технический каталог измерений и рисунков</a>.</p></html>'
    path=output/'index.html';path.write_text(text,encoding='utf-8',newline='\n')
    return dict(name=path.name,bytes=path.stat().st_size,sha256=_digest(path))


def render(specification, output, *, matplotlib_libs=None, channel_source='soma',
           decision_thresholds=None, shared_scales=None):
    from ..external_archive import validate_reference
    from ..native_evidence import load, number, require
    if matplotlib_libs is not None:
        sys.path.insert(0, str(Path(matplotlib_libs).resolve(strict=True)))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    require(channel_source in ('soma','lt_potential'), 'scientific_figure_unknown_channel_source')
    require((channel_source=='soma' and decision_thresholds is None) or
            (channel_source=='lt_potential' and type(decision_thresholds) is dict and
             decision_thresholds), 'scientific_figure_explicit_decision_thresholds_required')
    if decision_thresholds is not None:
        decision_thresholds={k:number(v) for k,v in decision_thresholds.items()}
    specification=Path(specification).resolve(strict=True)
    spec=load(specification);output=Path(output).resolve()
    require(spec.get('kind')=='timelearner_scientific_trial_figure_sources' and
            spec.get('schema_version')==1 and type(spec.get('trials')) is list and
            0<len(spec['trials'])<=256,'known_finite_figure_manifest_required')
    require(not output.exists(),'fresh_scientific_figure_output_required')
    root=specification.parent
    prepared=[];ids=set();limits={};response_limits={}
    for row in spec['trials']:
        identity=row['id'];require(type(identity) is str and identity and
            all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in identity) and
            identity not in ids,'unique_safe_figure_id_required');ids.add(identity)
        validate_reference(row['primary'])
        reference=row['observation'];relative=Path(reference['path'])
        require(not relative.is_absolute() and '..' not in relative.parts,'local_observation_path_required')
        path=(root/relative).resolve(strict=True)
        require(path.is_relative_to(root) and path.is_file() and
                path.stat().st_size==reference['bytes'] and _digest(path)==reference['sha256'],
                'figure_observation_bytes_changed')
        observation=load(path)
        require(observation.get('trial_id')==row['trial_id'] and observation.get('sample_id')==row['sample_id'],
                'figure_observation_identity_mismatch')
        if 'reset_policy' in row:
            require(row['reset_policy']==observation.get('reset_policy'),
                    'figure_declared_reset_policy_mismatch')
        require(observation.get('model_before')==row['model_revision'] and
                observation.get('model_after')==row['model_revision'],'figure_frozen_model_changed')
        require(observation.get('complete') is True and observation.get('valid') is True and
                observation.get('censored') is False,'complete_valid_trial_required_for_recognition_figure')
        samples=observation['samples'];require(type(samples) is list and samples,'recorded_samples_required')
        count=len(samples[0]['soma']);require(0<count<=256,'recorded_soma_dimension_required')
        begin,end,onset=(number(observation[k]) for k in ('begin','end','stimulus_onset'))
        frequency=number(observation['frequency_hz'])
        require(end>begin and begin<=onset<=end and frequency>0,'recorded_figure_window_required')
        require(number(observation['closed_at'])>=end-1e-9,'recognition_figure_window_not_closed')
        previous=None;times=[];potentials=[[] for _ in range(count)]
        for sample in samples:
            time=number(sample['time']);require(previous is None or time>previous,'unordered_figure_samples')
            require(len(sample['soma'])==count,'figure_soma_dimension_changed')
            require(previous is None or time-previous<=1.5/frequency,
                    'incomplete_recorded_grid_for_complete_recognition_figure')
            times.append(time-onset)
            for channel,value in enumerate(sample['soma']):potentials[channel].append(number(value))
            previous=time
        require(number(samples[0]['time'])<=begin+1/frequency+1e-9 and
                number(samples[-1]['time'])>=end-1/frequency-1e-9,'figure_samples_do_not_cover_window')
        stimuli=[number(v)-onset for v in observation['stimulus_times']]
        spikes=[number(v)-onset for v in observation['spike_times']]
        require(len(spikes)==observation['spike_count'],'figure_spike_count_mismatch')
        require(all(begin-onset<=v<=end-onset for v in stimuli+spikes),'figure_event_outside_window')
        expected=row['response']
        require(expected in ('TP','FP','TN','FN') and
            observation['label']==('target' if expected in ('TP','FN') else 'foil'),
            'figure_response_label_mismatch')
        require(expected not in ('TP','FP') or bool(spikes),'declared_response_has_no_recorded_spike')
        require(expected!='TN' or not spikes,'declared_true_negative_has_recorded_spike')
        # A missed target may have spikes outside its declared response window.
        # The production scorer decides this; the figure must retain the events.
        # This is a consistency check on an explicitly selected illustration,
        # not the production target timing criterion or a recalculated score.
        group=row['case_id'];require(type(group) is str and group,'figure_case_required')
        if channel_source=='lt_potential':
            require(observation.get('schema_version')==2 and
                    type(observation.get('threshold_potential_source')) is dict and
                    bool(observation['threshold_potential_source'].get('path')) and
                    all('lt_potential' in sample for sample in samples),
                    'scientific_figure_recorded_decision_channel_required')
            require(group in decision_thresholds,'scientific_figure_decision_threshold_missing')
            # Select an actually recorded column. The original observation and
            # its soma arrays remain byte-for-byte unchanged and archive-bound.
            potentials=[[number(sample['lt_potential']) for sample in samples]]
        for channel,values in enumerate(potentials):
            finite=[v for v in values if math.isfinite(v)];key=(group,channel)
            signal_high=max(finite)
            if channel_source=='lt_potential':finite=finite+[decision_thresholds[group]]
            low,high=limits.get(key,(min(finite),max(finite)))
            limits[key]=(min(low,min(finite)),max(high,max(finite)))
            baseline=values[0]
            response_low,response_high=response_limits.get(key,(baseline,signal_high))
            response_limits[key]=(min(response_low,baseline),max(response_high,signal_high))
        prepared.append((row,observation,times,potentials,stimuli,spikes,begin-onset,end-onset))
    require(decision_thresholds is None or set(decision_thresholds)=={r[0]['case_id'] for r in prepared},
            'scientific_figure_foreign_threshold_case')
    if shared_scales is not None:
        from ..dendr_figure_scales import checked_scales
        limits,response_limits=checked_scales(shared_scales,limits,response_limits)
    output.mkdir(parents=True)
    records=[]
    style={'font.family':'DejaVu Sans','font.size':10.5,'axes.titlesize':10.5,
           'axes.labelsize':10,'xtick.labelsize':9,'ytick.labelsize':9,
           'svg.fonttype':'none','savefig.facecolor':'white',
           # Tick precision changes the space needed by a vertical label.
           # Export the complete artists rather than cropping at the fixed
           # canvas edge; the sampled data and per-case limits are unchanged.
           'savefig.bbox':'tight','savefig.pad_inches':.06}
    with plt.rc_context(style):
        for row,observation,times,potentials,stimuli,spikes,left,right in prepared:
            frequency=number(observation['frequency_hz'])
            count=len(potentials)
            heading = [part for line in row['title'].splitlines()
                       for part in textwrap.wrap(line, width=66, break_on_hyphens=False)]
            heading.append(response_label(row['response'],stimuli,spikes))
            threshold_note=None
            if channel_source=='lt_potential':
                low,high=response_limits[(row['case_id'],0)]
                span=max(high-low,abs(low)*.01,1e-8)
                threshold=decision_thresholds[row['case_id']]
                if not low-.05*span<=threshold<=high+.08*span:
                    relation='выше' if threshold>high else 'ниже'
                    threshold_note='Порог '+format(threshold,'.10g')+' '+relation+' масштаба отклика'
                    # The note belongs outside the data axes: an opaque label
                    # inside the zoom can cover the measured maximum itself.
                    heading.append(threshold_note)
            extra_header = .2 * max(0, len(heading)-2)
            height=max(3.,1.7*count+.6) + extra_header
            fig,axes=plt.subplots(count,2,figsize=(6.35,height),squeeze=False)
            # Explicit margins are stable with twinned stimulus axes. Automatic
            # title positioning may otherwise overlap another row's ticks or
            # the two-line overall title after a short-window zoom.
            fig.subplots_adjust(left=.13,right=.98,bottom=.52/height,
                                top=1-(.67+extra_header)/height,hspace=.72,wspace=.31)
            peak_times=[]
            for values in potentials:
                maximum=max(v for v in values if math.isfinite(v))
                peak_times.append(times[next(i for i,v in enumerate(values) if v==maximum)])
            observed=stimuli+spikes+peak_times
            margin=min(.08,.12*(right-left))
            zoom_left=max(left,min([0.]+observed)-margin*.4)
            zoom_right=min(right,max(observed)+margin)
            if zoom_right-zoom_left<2/frequency:
                zoom_right=min(right,zoom_left+2/frequency)
            for channel,values in enumerate(potentials):
                low,high=limits[(row['case_id'],channel)]
                padding=max((high-low)*.08,1e-8)
                for column,window in enumerate(((left,right),(zoom_left,zoom_right))):
                    axis=axes[channel,column]
                    axis.plot(times,values,color='#1756a9',linewidth=1.25,zorder=3)
                    axis.set_xlim(*window)
                    if column==0:axis.set_ylim(low-padding,high+padding)
                    else:
                        response_low,response_high=response_limits[(row['case_id'],channel)]
                        response_span=max(response_high-response_low,abs(response_low)*.01,1e-8)
                        axis.set_ylim(response_low-.05*response_span,response_high+.08*response_span)
                    axis.grid(alpha=.22,linewidth=.5)
                    axis.ticklabel_format(axis='y',style='sci',scilimits=(-3,3),useMathText=True)
                    axis.set_title('Полное окно' if column==0 else 'Масштаб отклика',y=1.,pad=5)
                    if column==0:axis.set_ylabel('Сигнал решения\nусл. ед.' if channel_source=='lt_potential'
                                                else 'Участок '+str(channel+1)+'\nусл. ед.')
                    if channel_source=='lt_potential':
                        _decision_threshold(axis, decision_thresholds[row['case_id']])
                    if channel+1==count:axis.set_xlabel('Время от первого импульса, с')
                    input_axis=axis.twinx();input_axis.set_ylim(0,1.25);input_axis.set_yticks([])
                    input_axis.vlines(stimuli,0,1,color='#df7b20',linewidth=.9,alpha=.8,zorder=2)
                    for time in spikes:
                        axis.axvline(time,color='#a51b23',linestyle='--',linewidth=1,zorder=4)
            _checked_heading(fig, heading, height)
            # Explicit prose caption in the DOCX explains the common colour key.
            paths=[]
            for suffix in ('png','svg'):
                path=output/(row['id']+'.'+suffix)
                fig.savefig(path,dpi=220);paths.append(path)
            plt.close(fig)

            # A zoom around events and maxima can end before a later, lower
            # positive lobe. Keep the full-time positive-scale view as well.
            full,full_axes=plt.subplots(count,1,figsize=(6.35,height),squeeze=False)
            # With several twinned axes, a tight-bbox export can move the lower
            # rows' y labels outside the saved viewport. Keep a fixed canvas
            # and enough left space for the actual four-channel tick labels.
            fixed_full_canvas = count > 1
            full.subplots_adjust(left=.20 if fixed_full_canvas else .13,right=.98,bottom=.52/height,
                                 top=1-(.67+extra_header)/height,hspace=.72)
            for channel,values in enumerate(potentials):
                axis=full_axes[channel,0];low,high=response_limits[(row['case_id'],channel)]
                span=max(high-low,abs(low)*.01,1e-8)
                axis.plot(times,values,color='#1756a9',linewidth=1.25,zorder=3)
                axis.set_xlim(left,right);axis.set_ylim(low-.05*span,high+.08*span)
                axis.grid(alpha=.22,linewidth=.5)
                axis.ticklabel_format(axis='y',style='sci',scilimits=(-3,3),useMathText=True)
                axis.set_ylabel('Сигнал решения\nусл. ед.' if channel_source=='lt_potential'
                                else 'Участок '+str(channel+1)+'\nусл. ед.')
                if channel_source=='lt_potential':
                    _decision_threshold(axis, decision_thresholds[row['case_id']])
                if channel==0:axis.set_title('Положительный отклик — полное окно',y=1.,pad=5)
                if channel+1==count:axis.set_xlabel('Время от первого импульса, с')
                input_axis=axis.twinx();input_axis.set_ylim(0,1.25);input_axis.set_yticks([])
                input_axis.vlines(stimuli,0,1,color='#df7b20',linewidth=.9,alpha=.8,zorder=2)
                for time in spikes:axis.axvline(time,color='#a51b23',linestyle='--',linewidth=1,zorder=4)
            if fixed_full_canvas:
                full.set_dpi(220)
            _checked_heading(full, heading, height)
            if fixed_full_canvas:
                _checked_axis_canvas(full, full_axes[:,0])
            full_paths=[]
            with plt.rc_context({'savefig.bbox':None} if fixed_full_canvas else {}):
                for suffix in ('png','svg'):
                    path=output/(row['id']+'-positive-full.'+suffix)
                    full.savefig(path,dpi=220);full_paths.append(path)
            plt.close(full)
            native_detail=None
            if channel_source=='lt_potential':
                centre=spikes[0] if spikes else peak_times[0]
                window=(max(left,centre-6/frequency),min(right,centre+6/frequency))
                indices=[i for i,t in enumerate(times) if window[0]-1e-12<=t<=window[1]+1e-12]
                require(len(indices)>=2,'scientific_figure_native_detail_requires_samples')
                local_rows=[[times[i],potentials[0][i],number(observation['samples'][i]['stimulus'])]
                            for i in indices]
                detail_heading=_detail_heading(heading,threshold_note)
                detail_extra=.22*max(0,len(detail_heading)-4)
                detail_height=3.8+detail_extra
                detail,detail_axes=plt.subplots(1,2,figsize=(6.35,detail_height),squeeze=False)
                detail.subplots_adjust(left=.13,right=.94,bottom=.836/detail_height,
                    top=1-(1.292+detail_extra)/detail_height,wspace=.42)
                for column,axis in enumerate(detail_axes[0]):
                    axis.plot([r[0] for r in local_rows],[r[1] for r in local_rows],
                        color='#1756a9',linewidth=1.1,marker='o',markersize=3)
                    low,high=(limits if column==0 else response_limits)[(row['case_id'],0)]
                    span=max(high-low,abs(low)*.01,1e-8)
                    axis.set_ylim(low-.05*span,high+.08*span);axis.set_xlim(*window)
                    _decision_threshold(axis, decision_thresholds[row['case_id']])
                    for t in spikes:axis.axvline(t,color='#a51b23',linestyle='--',linewidth=1)
                    axis.set_title('Полный диапазон' if column==0 else 'Положительная область',pad=8)
                    axis.set_xlabel('От первого импульса, с');axis.grid(alpha=.22,linewidth=.5)
                    axis.ticklabel_format(axis='x',style='plain',useOffset=False)
                    if column==0:axis.set_ylabel('Сигнал решения, усл. ед.')
                    stimulus_axis=axis.twinx()
                    stimulus_axis.step([r[0] for r in local_rows],[r[2] for r in local_rows],where='post',
                        color='#df7b20',alpha=.65,linewidth=1)
                    stimulus_axis.set_ylim(0,1.25);stimulus_axis.set_yticks([0,1])
                    if column==1:stimulus_axis.set_ylabel('Входной импульс')
                _checked_heading(detail,detail_heading,detail_height)
                detail_paths=[]
                for suffix in ('png','svg'):
                    path=output/(row['id']+'-native-detail.'+suffix)
                    detail.savefig(path,dpi=220);detail_paths.append(path)
                plt.close(detail)
                native_detail=dict(time_limits=list(window),sample_indices=indices,
                    recorded_time_lt_stimulus_rows=local_rows,
                    centre_kind='first_recorded_spike' if spikes else 'first_recorded_global_maximum',
                    source_sample_count=len(times),no_downsampling=True,
                    files=[dict(name=p.name,bytes=p.stat().st_size,sha256=_digest(p))for p in detail_paths])
            record=dict(id=row['id'],case_id=row['case_id'],response=row['response'],
                title=row['title'],trial_id=row['trial_id'],sample_id=row['sample_id'],
                actual_reset_policy=observation.get('reset_policy'),
                complete_heading_within_image=True, heading_lines=heading,
                source_primary=row['primary'],source_observation=row['observation'],
                model_revision=row['model_revision'],onset=observation['stimulus_onset'],
                relative_stimulus_times=stimuli,relative_spike_times=spikes,
                declared_pattern_isi_s=list(observation['pattern_isi']),
                recorded_interstimulus_intervals_s=[b-a for a,b in zip(observation['stimulus_times'],observation['stimulus_times'][1:])],
                relative_begin=left,relative_end=right,frequency_hz=frequency,
                channel_source=channel_source,recorded_channel_maximum_times=peak_times,
                export_bbox='tight',export_padding_inches=.06,
                plotted_channel_count=count,soma_count=len(observation['samples'][0]['soma']),
                limits_scope='all declared illustrated trials of this case',
                response_limits_scope='right panels: above recorded initial level; shared within case and channel; full recharge remains in left panels',
                positive_full_view=dict(full_observation_window=True,late_positive_lobes_retained=True,
                    fixed_canvas=fixed_full_canvas,axis_decorations_within_canvas_checked=fixed_full_canvas,
                    negative_recharge_shown_in_primary_full_window=True,
                    amplitude_limits_shared_with_other_trials_of_case=True,
                    potential_limits=[list(axis.get_ylim()) for axis in full_axes[:,0]],
                    files=[dict(name=p.name,bytes=p.stat().st_size,sha256=_digest(p)) for p in full_paths]),
                data_rescaled=False,files=[dict(name=p.name,bytes=p.stat().st_size,sha256=_digest(p)) for p in paths])
            if channel_source=='soma':record['recorded_soma_maximum_times']=peak_times
            else:
                record['decision_threshold']=decision_thresholds[row['case_id']]
                low,high=record['positive_full_view']['potential_limits'][0]
                record['threshold_clipped_in_positive_full_view']=not low<=record['decision_threshold']<=high
                record['recorded_channel_descriptor']=observation['threshold_potential_source']
                record['native_event_detail']=native_detail
            records.append(record)
    result=dict(kind='timelearner_scientific_trial_figures',schema_version=1,
        sources_sha256=_digest(specification),figures=records,renderer='Matplotlib',
        matplotlib_version=matplotlib.__version__,scientific_verdict=None,
        classification_recomputed=False,archive_provenance_reaudited_by_renderer=False,
        visually_reviewed=False)
    if shared_scales is not None:result['common_scales']=shared_scales
    result['html_viewer']=_index(output,records,observation_root=root)
    # This file is newly created by the renderer. Settle its own CIFS attributes
    # before a strict cache collector reads it; immutable sources stay strict.
    from ..generated_metadata import write_json_record
    write_json_record(output/'manifest.json',result,output_root=output)
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--matplotlib-libs',type=Path)
    parser.add_argument('--channel-source',choices=('soma','lt_potential'),default='soma')
    parser.add_argument('--decision-thresholds',type=Path)
    args=parser.parse_args(argv)
    thresholds=json.loads(args.decision_thresholds.read_bytes()) if args.decision_thresholds else None
    result=render(args.sources,args.output,matplotlib_libs=args.matplotlib_libs,
                  channel_source=args.channel_source,decision_thresholds=thresholds)
    print(json.dumps(dict(figures=len(result['figures']),visually_reviewed=False)))


if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
    from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import main as run
    run()

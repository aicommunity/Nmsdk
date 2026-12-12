"""Whole-panel association from accepted527 rows; no model replay or tuning."""
import collections
import csv
import json
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer751-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_accepted527_panel_association751' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','threshold_change_allowed','new_claims_allowed')),'finite_read_only_scope')
ctx=support.PeerControl(751,Path(__file__),P,source_files=4)
OUT=D/'Reviews/p8-frozen-panel751-analysis-01'
ACCEPTED=D/'Reviews/p8-whole-Evaluation527-reading-01'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-evaluation525527/'
NAMES=('verification.json','owner.json','independent-reading.json','closed-provenance.json')

def summarize(rows):
    support.need(len(rows)==257 and [r['ordinal'] for r in rows]==list(range(257)),'all_257_ordered_trials')
    counts=collections.Counter();groups={};spikes=collections.Counter();table=[]
    for row in rows:
        label=row['classification'];packet=row['terminal_packet_counts'];onsets=row['native_spike_onset_ticks']
        support.need(label in ('TP','FP','FN','TN') and len(packet)==4 and
            all(type(n) is int and n>=0 for n in packet) and type(onsets) is list and
            all(type(t) is int and t>=0 for t in onsets) and onsets==sorted(onsets),'actual_measurement_shape')
        support.need(row['threshold']==0.054520671118012246 and row['phase']=='IndependentTest' and
            row['receiver_id']=='R01','unchanged_freeze_and_phase')
        if all(n==4 for n in packet):state='four_on_every_terminal'
        elif all(n>=4 for n in packet):state='extra_without_loss'
        elif all(n<=4 for n in packet):state='loss_without_extra'
        else:state='mixed_loss_and_extra'
        counts[label]+=1;groups.setdefault(state,collections.Counter())[label]+=1;spikes[(label,len(onsets))]+=1
        table.append(dict(ordinal=row['ordinal'],sample_id=row['sample_id'],classification=label,
            packet_count_state=state,terminal_counts=';'.join(map(str,packet)),
            native_spike_count=len(onsets),native_spike_onset_ticks=';'.join(map(str,onsets))))
    support.need(dict(counts)==dict(TP=1,FP=2,TN=254) and sum(counts.values())==257,'accepted_panel_marginals')
    support.need([r['ordinal'] for r in table if r['classification']=='FP']==[19,59],'same_two_FP')
    return dict(complete=True,confusion={k:counts[k] for k in ('TP','FP','FN','TN')},negative_trials=256,
        target_trials=1,false_positive_fraction=counts['FP']/256,
        packet_count_groups={state:{k:v[k] for k in ('TP','FP','FN','TN')} for state,v in sorted(groups.items())},
        native_spike_count_groups=[dict(classification=k[0],spikes_per_window=k[1],windows=n)
            for k,n in sorted(spikes.items())],causal_mechanism_established=False,
        universal_accuracy_estimated=False,threshold_changed=False),table

def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,threshold_changed=False,
        primary_traces_reprocessed=False,new_claims_created=False,full_audit_complete=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False);(OUT/'Tables').mkdir();(OUT/'Sources').mkdir()
        records={}
        for name in NAMES:
            path=ACCEPTED/name;records[name]=support.record(path)
            support.need(records[name]['bytes']<=1024**2 and path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),
                'exact_Git_pinned527_'+name)
            (OUT/'Sources'/name).write_bytes(path.read_bytes())
        support.need(support.natural(support.read(ACCEPTED/'owner.json')),'natural_original_reader_closure')
        accepted=support.read(ACCEPTED/'verification.json')
        support.need(accepted['complete'] is accepted['all_Evaluation_windows_and_native_frames_independently_read'] is True and
            accepted['windows']==266 and accepted['all_dense_scalars']==119703990,'full_original527_acceptance')
        allrows=support.read(ACCEPTED/'independent-reading.json')['rows']['R01']
        rows=[r for r in allrows if r['phase']=='IndependentTest']
        result,table=summarize(rows)
        result.update(producer_root=own['root_commit'],producer_bin=own['bin_commit'],input_records=records,
            source_windows=266,analyzed_main_test_windows=257,primary_traces_reprocessed=False,models_executed=False,
            source='Previously independently read complete527 measurement rows, not a new waveform decoder')
        support.save(OUT/'panel-summary.json',result)
        with (OUT/'Tables/panel-events.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(table[0]));writer.writeheader();writer.writerows(table)
        with (OUT/'Tables/packet-count-classification.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['packet_count_state','TP','FP','FN','TN'])
            for state,counts in result['packet_count_groups'].items():writer.writerow([state,*[counts[k] for k in ('TP','FP','FN','TN')]])
        g=result['packet_count_groups'];extra_tn=g.get('extra_without_loss',{}).get('TN',0)
        lines=['# P8, 25 мс: ошибки распознавания и число проводимых событий','',
            '## Постановка и способ анализа','',
            'Один генератор предъявляет пачку M=4 четырём полным аксонным путям; получатель и порог заморожены после Cal. '
            'Использованы все257 строк основной Test-панели из принятого независимого чтения527. '
            'Новые модельные вычисления, обучение и подбор порога не выполнялись. '
            'Полные трассы повторно не декодировались; предмет анализа — сохранённые сводные измерения.', '',
            '## Результаты','',
            '| Число терминальных событий | TP | FP | FN | TN |','|---|---:|---:|---:|---:|']
        names={'four_on_every_terminal':'По4на каждом терминале','extra_without_loss':'Есть дополнительные, нет потерь по числу',
            'loss_without_extra':'Есть потери по числу, нет дополнительных','mixed_loss_and_extra':'Потери и дополнительные на разных терминалах'}
        for state,counts in g.items():lines.append('| '+names[state]+' | '+' | '.join(str(counts[k]) for k in ('TP','FP','FN','TN'))+' |')
        lines += ['', 'На фиксированной панели TP=1, FP=2, FN=0, TN=254: два ложных ответа на256отрицательных примеров '
            '(0,78125%). Это описание данной панели, не универсальная вероятность ошибки. '
            'Один целевой пример не позволяет оценить устойчивость чувствительности для произвольных целей.', '',
            'Один FP имеет по5событий на терминалах, другой — по4. Число TN в группе с дополнительными событиями '
            f'равно {extra_tn}. Совпадение числа событий с M само по себе не доказывает '
            'сохранность формы и соответствия исходным импульсам. Причинность по этой таблице не устанавливается.', '',
            '## Выводы и следующий различающий шаг','',
            'Два FP сами по себе не служат основанием отклонить алгоритм. Исторический строгий критерий отсутствия '
            'ошибок остаётся невыполненным отдельным показателем. Приемлемость ошибки требует прикладной постановки; '
            'требование гарантированных100% не вводится.', '',
            'Механизм следует разделить на проведение пачки и ответ получателя. Для FP с четырьмя терминальными '
            'событиями гипотеза «ошибка только из-за пятого импульса» недостаточна. Следующий анализ сохранённых '
            'потенциалов должен сопоставить фактическую временную близость входов, суммирование и генерацию ответа. '
            'Для4→5 нужен отдельный конечный контраст локализованного сегмента; широкий перебор не требуется.', '',
            'Test просмотрен: любая доработка по этому анализу использует его как разведочный. '
            'Порог и правила настраиваются по Train/Cal; независимая проверка новой версии требует неиспользованного holdout.', '',
            'Потенциалы и пороги выражены в условных единицах. Основные точные строки и число всех выходных спайков '
            'даны в Tables/panel-events.csv. Источники и контрольные суммы сохранены вместе с выпуском.']
        (OUT/'Report.ru.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
        support.need(all(support.record(ACCEPTED/name)==row for name,row in records.items()),'original_sources_unchanged')
        files=[]
        for path in sorted(OUT.rglob('*')):
            if path.is_file():files.append(dict(name=path.relative_to(OUT).as_posix(),**support.record(path)))
        support.save(OUT/'manifest.json',dict(kind='axone_P8_saved_panel_association_report751',files=files,
            destination=r'E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-12-P8-panel751',
            models_executed=False,causal_mechanism_established=False))
        value.update(complete=True,analyzed_main_test_windows=257,confusion=result['confusion'],
            packet_count_groups=g,original_sources_unchanged=True,manifest=support.ref(OUT/'manifest.json'))
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

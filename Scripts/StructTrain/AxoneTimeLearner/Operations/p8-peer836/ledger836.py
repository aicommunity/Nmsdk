"""Scientific supplement from four closed readings."""
from pathlib import Path
import csv,sys,traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer836-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_ledger836' and P['node']=='AQUA3060' and
     not any(v for k,v in P.items() if k.endswith('_allowed')),'report_only')
ctx=support.PeerControl(836,Path(__file__),P,source_files=4)
OUT=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-ledger836-scientific-01')
def spread(packet):
    if not packet or list(map(len,packet))!=[4]*4:return None
    d=[x[i] for i,x in enumerate(packet)]
    return max(d)-min(d)


def assemble(b,t,short,long):
    need(t['frequency_hz']==20000 and b['required_original17_total']==17,'scope')
    registry={x['attempt_id']:x for x in b['registry']}
    cases={k:('read' if x['full_reading_complete'] else 'pending_reading')
           for k,x in registry.items() if x['required_in_original17']}
    need(len(cases)==17 and list(cases.values()).count('read')==2,'initial_population')
    pairs={x['span']:x for x in long['pairs']}
    pairs[50]=short
    managed=[];teachers=[];coverage=[];activity=[]
    for span in P['spans']:
        m,=[x for x in b['managed'] if x['span_ms']==span]
        a,=[x for x in t['rows'] if x['span_ms']==span]
        need(m['attempt_id']==a['attempt'] and m['training']['state']==a['state'],'lineage')
        need([(x['initial'],x['final'],x['change']) for x in a['paths']]==
             [(x['initial_tick'],x['final_tick'],x['change_ticks']) for x in m['delays']],'delays')
        def target(r):
            need(r['span_ms']==span and r['source_targets'][0]['signature_sha256']==
                 m['source_targets'][0]['signature_sha256'],'input')
        initial=spread(a['first']);final=spread(a['last'])
        bad=span==50
        need(a['first_counts_dense']==([5]*4 if bad else [4]*4) and
             (initial is None)==bad and (final is None)==bad,'fronts')
        managed.append([span,m['attempt_id'],m['source_targets'][0]['signature_sha256'],
                        *a['first_counts_dense'],m['training_windows'],a['state'],m['training']['delay_edits'],
                        *[x['change'] for x in a['paths']],initial,final,m['maximum_absolute_timing_error_s'],
                        m['calibration_windows'],m['calibration_state'],m['threshold'] if not bad else None])
        pair=pairs[span]
        c=[x for x in pair['contrasts'] if x['matched']][-1]
        need(c['output_counts']==[0,0] and c['terminal_counts']==[a['first_counts_dense']]*2,'local_events')
        f,p=c['spread_ticks']
        teachers.append([span,c['index'],*c['delay_delta_ticks'],f,p,None if bad else f-p,*c['output_counts']])
        for run,role in zip(pair['runs'],['teacher_frozen','teacher_plastic'],strict=True):
            key=run['attempt'];r=registry[key];target(r)
            actor=run['actors']['native']
            need(r['method']==role and r['initial_delay_ticks']==[100,140,220,40] and
                 str(actor['creation_filetime'])==str(r['native_identity']['creation_filetime']) and
                 actor['pid']==r['native_identity']['pid'],'identity')
            if bad:need(key not in cases and actor['natural'] and r['full_reading_complete'],'previous')
            else:
                need(cases[key]=='pending_reading' and actor['returncode']==1460 and actor['execution']=='timeout','partial')
                cases[key]='partial_timeout'
            phases=run['coverage']['phases'] if bad else run['coverage']
            for name in ('Train','Joint','Cal'):
                phase=phases[name]
                counts=[phase[x] for x in ('byte_verified','incomplete','rejected','absent')]
                need(sum(counts)==phase['maximum'],'accounting')
                coverage.append([span,role,key,actor['execution'],name,*counts])
        for key,r in registry.items():
            if r['span_ms']!=span or not r['family'].startswith('activity'):continue
            target(r)
            if cases[key]=='read':
                metrics=r['scientific_metrics'];tr=metrics['training'];cal=metrics['calibration']
                receiver,=tr['receiver_outcomes']
                need(tr['terminal_packet_counts']==[[5]*4] and span==50,'activity50')
                activity.append([span,r['method'],key,tr['windows'],receiver['state'],receiver['delay_edits'],
                                 cal['windows'],cal['recipient_outcomes'][0]['state']])
    need(len(activity)==2 and len(coverage)==30,'coverage')
    queue=b['queued_Test200']['attempt_id']
    need(queue not in cases and b['queued_Test200']['span_ms']==200,'distinct')
    jobs=[[k,registry[k]['span_ms'],registry[k]['family'],s] for k,s in cases.items()]
    jobs.append([queue,200,'Test200','awaiting_start_evidence'])
    test=b['accepted_Test25'];score=test['primary_Test']
    need(test['complete'] and score['windows']==257 and test['span_ms']==25,'test25')
    tests=[[25,*[score[x] for x in ('TP','FP','FN','TN','criterion_satisfied')],
            test['cold_native_waveform_equal'],test['cold_spike_onsets_equal']]]
    return dict(managed=('ms attempt input_sha256 n1 n2 n3 n4 train_windows state edits delta1 delta2 delta3 delta4 first_ticks last_ticks residual_s cal_windows cal_state threshold',managed),
        teacher=('ms ordinal delta1 delta2 delta3 delta4 frozen_ticks plastic_ticks improvement_ticks frozen_outputs plastic_outputs',teachers),
        coverage=('ms role attempt execution phase byte_verified incomplete rejected absent',coverage),
        activity=('ms role attempt train_windows state edits cal_windows cal_state',activity),
        jobs=('attempt ms family evidence',jobs),test=('ms TP FP FN TN strict cold_waveform_equal cold_onsets_equal',tests))


def report(tables):
    rows=[]
    for a,c in zip(tables['managed'][1],tables['teacher'][1],strict=True):
        fmt=lambda t:'—' if t is None else f'{t/20:.2f}'.replace('.',',')
        rows.append(f'| {a[0]} | {a[3]} | {a[7]} / {a[17]} | {fmt(a[14])} → {fmt(a[15])} | {c[1]} | {fmt(c[6])} → {fmt(c[7])} |')
    return """# Синхронизация четырёх событий на пяти длительностях

Срез на 12 декабря 2026 г. по чтениям 770, 789, 826 и 829. Источник подаёт
один и тот же для данной длительности паттерн matrix_7 на четыре пути.
Время измерено при 20 кГц. Размах равен разности между самым поздним
и самым ранним из четырёх выбранных фронтов. На пути i выбран фронт i.

| Длительность, мс | Фронтов на каждом выходе в начале | Окон управляемого Train / Cal | Управляемый метод, начало → конец, мс | Номер окна с учителем | Учитель, без пластичности → с ней, мс |
|---:|---:|---:|---:|---:|---:|
"""+'\n'.join(rows)+"""

**Стрелки имеют разный смысл.** У управляемого метода это два момента
одного обучения при исходных задержках 40 тактов. Для учителя сопоставлены
два опыта с начальными задержками 100, 140, 220, 40 тактов в последнем
общем окне из заранее выбранных для диагностики. Нумерация с нуля.
Разную начальную геометрию и бюджет нельзя приписывать действию алгоритма.
Прямого сравнения скорости обучения эта таблица не даёт.

**50 мс.** При четырёх входных импульсах каждый терминал выдал пять.
Прочерк исключает произвольный выбор четырёх из пяти. В первом окне
обоих опытов с учителем ответов получателя не было. При обратной связи
от получателя оба опыта также дали пять фронтов на каждом пути,
ноль изменений задержек и NoMeasuredGap. Это сбой сохранения событий.
Считать его повторным ответом получателя оснований нет.

**Управляемое обучение.** Для остальных длительностей за 14 окон
внесено по три изменения задержек. Калибровка подтверждена за 51 окно.
У 25 мс Cal получена отдельным продолжением сохранённого Train.
Нулевой остаток по границам плато в журнале совместим с размахом
фронтов в один такт (0,05 мс). На 50 мс порог не подтверждён.

**Независимая оценка.** В этом срезе полностью прочитан Test25.
Один целевой пример распознан, из 256 отвлекающих два вызвали ответ.
Строгий критерий не выполнен. При холодном восстановлении форма сигнала
и времена спайков совпали. Одного целевого примера недостаточно для
оценки устойчивости к вариациям цели. Для изменённой модели эти данные
уже разведочные. Остальные Test не включены до независимого чтения.

**Границы среза.** Из исходных 17 опытов полностью прочитаны два с
обратной связью от получателя, восемь с учителем достигли лимита времени,
семь ждут итогового чтения. Отдельно учтён Test200. Более ранняя пара
с учителем на 50 мс в 17 не входит. В неполных опытах сохранность байтов
не доказывает правильность сигналов. Диагностические окна не заменяют
приёмку всего опыта. Отсутствие результата не является нулевой ошибкой.

## Данные для проверки

* [Управляемое обучение](Tables/managed.csv) — первые счётчики, изменения
  задержек и размахи в тактах, максимальный остаток в секундах, порог в условных единицах.
* [Пары с учителем](Tables/teacher.csv) — разности задержек с пластичностью
  относительно контроля и размахи в тактах, число ответов в выбранном окне.
* [Полнота записей](Tables/coverage.csv) — числа окон по состоянию файлов для каждой фазы.
* [Обратная связь от получателя](Tables/activity.csv) — полностью прочитанные пары.
* [Test и холодный запуск](Tables/test.csv) — только подтверждённые оценки.
* [Реестр 17 + 1](Tables/jobs.csv) — состояние доказательств, без проверки текущей загрузки машин.
* [Происхождение](Sources.json) — ссылки и контрольные суммы. Пустое поле означает отсутствие оценки.
"""


def worker():
    v=dict(complete=False,models_executed=False,full_goal_complete=False)
    try:
        own,_=ctx.declaration()
        refs=[];proof={}
        def pinned(path,sha):
            ref=support.ref(path)
            need(ref['sha256']==sha,'digest')
            refs.append(ref)
            return support.read(path)
        for tag,(o,h) in P['sha256_owner_verification'].items():
            base=support.C/f'p8-peer{tag}-aqua3060-01'
            need(support.natural(pinned(base/'owner.json',o)),'owner')
            proof[tag]=pinned(base/'verification.json',h)
            need(proof[tag]['complete'],'reading')
        ref=proof['770']['results']
        b=pinned(ref['path'],ref['sha256'])
        ref=proof['789']['manifest']
        manifest=pinned(ref['path'],ref['sha256'])
        t=pinned(Path(ref['path']).parent/'Results.json',manifest['files']['Results.json']['sha256'])
        tables=assemble(b,t,proof['826'],proof['829'])
        OUT.mkdir(exist_ok=False)
        (OUT/'Tables').mkdir()
        for name,(header,rows) in tables.items():
            need(all(len(x)==len(header.split()) for x in rows),'width')
            with (OUT/f'Tables/{name}.csv').open('x',encoding='utf-8-sig',newline='') as stream:
                writer=csv.writer(stream)
                writer.writerow(header.split())
                writer.writerows(rows)
        support.save(OUT/'Sources.json',dict(records=refs,root=own['root_commit'],bin=own['bin_commit']))
        (OUT/'Report.ru.md').write_text(report(tables),encoding='utf-8')
        members={p.relative_to(OUT).as_posix():support.record(p) for p in OUT.rglob('*') if p.is_file()}
        need(len(members)==8 and sum(x['bytes'] for x in members.values())<=P['maximum_output_bytes'] and
             all(support.ref(r['path'])==r for r in refs),'complete_release')
        ctx.declaration()
        v.update(complete=True,rows={k:len(x) for k,(_,x) in tables.items()},
            manifest=support.save(OUT/'manifest.json',dict(files=members,post_hoc=True,
            destination=r'E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-12-P8-ledger836')))
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':
    raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

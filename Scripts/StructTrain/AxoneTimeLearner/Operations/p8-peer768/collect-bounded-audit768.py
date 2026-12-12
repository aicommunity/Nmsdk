"""Synthesize accepted five-span evidence and snapshot original jobs, without replay."""
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys
import time
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer768-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_peer_closed_transport as transport
import p8_server15_cohost_resources as actors
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_bounded_evidence_synthesis768' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','compiler_allowed','new_claims_allowed','new_reservations_allowed')),
    'synthesis_without_execution_authority')
ctx=support.PeerControl(768,Path(__file__),P,source_files=8)
OUT=D/'Reviews/p8-bounded768-five-span-synthesis-01'
DESTINATION=r'E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-12-P8-bounded-five-spans'


def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def target_signature(binding):
    results=[]
    for row in binding['receiver_targets']:
        original=row['original_row'];isi=original['isi_s'];ticks=original['expected_source_ticks']
        support.need(len(isi)==len(ticks)==4 and all(type(t) is int for t in ticks),'four_declared_source_events')
        signature=dict(M=4,frequency_hz=binding['frequency_hz'],initial_and_ISI_binary64=[struct.pack('>d',v).hex() for v in isi],
            expected_source_ticks=ticks)
        results.append(dict(receiver_id=row['receiver_id'],target_sample_id=row['target_sample_id'],
            initial_and_ISI_s=isi,expected_source_ticks=ticks,three_ISI_ticks=[b-a for a,b in zip(ticks,ticks[1:])],
            signature_sha256=digest(signature),binary64_signature=signature))
    return results


def managed_row(spec,document,track,parent):
    reading=document(spec['reading']);proof=document(spec['proof']);owner=document(spec['owner'])
    support.need(reading['complete'] is proof['complete'] is True and support.natural(owner),'accepted_managed_reading_and_actual_owner')
    if 'calibration_proof' in spec:
        calproof=document(spec['calibration_proof']);support.need(calproof['complete'] is True and
            support.natural(document(spec['calibration_owner'])),'accepted_explicit_calibration_continuation')
    else:calproof=proof
    calibration=calproof['calibration'];training=reading['training'];outcome=training['receiver_outcomes'][0]
    support.need(calibration['complete'] is training['complete'] is True and len(training['receiver_outcomes'])==1,'one_complete_recipient')
    from p8_scientific_artifact_reading import Study
    root=D/'NativeChecks'/spec['attempt_id'];study=Study(root/'native-gate/native/P8ScientificTrainCal')
    def selected(name):
        value=study.json(name);record=study.named(name)
        track(study.root/record['path'],dict(bytes=record['stored_bytes'],sha256=record['stored_sha256']));return value
    track(study.root/'study.json');condition=selected('case.json');report=selected('training-report.json')
    support.need(condition==document(spec['runtime_case_blob']),'original_stored_case_equals_published_runtime_case')
    support.need(condition['id']==reading['case_id'] and condition['training_binding']['method']=='managed' and
        condition['training_binding']['M']==4 and condition['training_binding']['frequency_hz']==20000,'same_original_managed_M4_case')
    support.need(study.summary['complete'] is spec['original_execution_complete'],'preserve_original_execution_outcome')
    if not spec['original_execution_complete']:
        support.need(reading['original_TrainCal_attempt_complete'] is False and
            study.summary['reason']==reading['original_failure_preserved'],'failed_original_not_promoted_by_retained_phase')
    journal=report['receivers'][0]['training_at_closed_session']
    support.need(journal['state']==outcome['state'] and journal['training_complete'] is outcome['exact'],'same_original_terminal_training_report')
    first=selected('train0.json');last=selected('train'+str(training['windows']-1)+'.json')
    targets=target_signature(condition['training_binding'])
    support.need([e['onset_tick'] for e in first['source_events']]==targets[0]['expected_source_ticks'],'actual_source_onsets_equal_declared_ticks')
    history=parent.TreeHistory(condition);rid=targets[0]['receiver_id']
    initial=history.observe(first['tree_model_identity'],rid);final=history.observe(last['tree_model_identity'],rid)
    support.need(history.sha==calibration['tree_sha256'],'accepted_Cal_preserves_trained_tree')
    delays=[dict(path='axon_p'+str(i+1),initial_stored_s=a,final_stored_s=b,
        initial_tick=math.floor(a*20000),final_tick=math.floor(b*20000),change_ticks=math.floor(b*20000)-math.floor(a*20000))
        for i,(a,b) in enumerate(zip(initial,final))]
    certificate=journal.get('final_certificate');residuals=certificate['residuals'] if isinstance(certificate,dict) else None
    if residuals is not None:
        support.need(len(residuals)==4,'all_four_terminal_residuals')
        maximum=max(max(abs(r['timing_low']),abs(r['timing_high'])) for r in residuals)
    else:maximum=None
    calout=calibration['recipient_outcomes'][0];physical=condition['training_binding']['physical_and_algorithm_parameters']
    recipe=dict(source=physical['source'],axon=physical['axon'],receiving_bank_domain=physical['receiving_bank_domain'],
        receiver_archive_sha256=physical['receiver_reference']['archive_sha256'],initial_delay_ticks=physical['initial_delay_ticks'],frequency_hz=20000)
    request_path=root/'native-gate/process/request.json';request=support.read(request_path);track(request_path)
    runtime=request['runtime']
    return dict(span_ms=spec['span_ms'],case_id=condition['id'],attempt_id=spec['attempt_id'],
        original_execution_complete=spec['original_execution_complete'],original_failure=study.summary.get('reason') if not spec['original_execution_complete'] else None,
        Cal_lineage=spec['Cal_lineage'],source_targets=targets,physical_recipe=recipe,physical_recipe_sha256=digest(recipe),
        runtime_fingerprint=runtime['runtime_fingerprint'],executable_sha256=runtime['executable']['sha256'],
        compiled_pulse_basis=runtime.get('build_flags',{}).get('compiled_library_basis_pulse'),
        training=outcome,training_windows=training['windows'],training_dense_scalars=training['dense_scalars'],
        terminal_packet_counts=training['terminal_packet_counts'],delays=delays,final_residuals=residuals,
        maximum_absolute_timing_error_s=maximum,timing_tolerance_s=.0001,
        calibration_state=calout['state'],calibration_windows=calibration['windows'],Cal_dense_scalars=calproof['Cal_dense_scalars'],
        threshold=calout['threshold'],receiver_model_sha256=calibration['final_receiver_fingerprints'][rid]['model_sha256'],
        tree_sha256=calibration['tree_sha256'],previous_full_numeric_reading_reused=True,
        published_runtime_case_blob=spec['runtime_case_blob'],stored_case_equals_published_runtime_case=True,
        new_full_trace_reading_performed=False,selected_reports_and_physical_snapshots_extracted=True)


def source_rows(definition,binding):
    family=definition['family']
    if family=='frozen480':
        case=binding['case'];native=binding['actors'][1];owner=binding['actors'][0]
        return [dict(attempt_id=case['attempt_id'],case_id=case['case_id'],execution_node='AQUA3060',
            admission=case,origin_primary=binding['original_primary'],native_identity=native['observation']['identity'],
            owner_identity=owner['observation']['identity'],span_ms=480)]
    cases=binding['cases'];return list(cases.values()) if type(cases) is dict else cases


def snapshot_case(definition,source,configuration,baseline_signatures,track):
    family=definition['family'];admission=source['admission'];span=admission.get('span_ms')
    if span is None:span=int(re.search(r'span(\d+)',source['case_id'])[1])
    node=source.get('execution_node') or ('MINIPC' if family=='activity50' else 'AQUA3060')
    row=dict(family=family,attempt_id=source['attempt_id'],case_id=source['case_id'],span_ms=span,execution_node=node,
        required_in_original17=not(family=='teacher' and span==50),origin_primary=source['origin_primary'],
        native_identity={k:source['native_identity'][k] for k in ('pid','creation_filetime','job_name')},
        full_reading_complete=False,closed_failure_or_partial_accounted=False,scientific_metrics=None,
        source_configuration=admission['generated_config_workspace_path'],configuration_sha256=digest(configuration))
    if 'training_binding' in configuration:
        targets=target_signature(configuration['training_binding']);row['source_targets']=targets
        row['first_target_equals_managed_same_span']=targets[0]['signature_sha256']==baseline_signatures[span]
        row['method']=configuration['training_binding']['method']
        row['initial_delay_ticks']=configuration['training_binding']['physical_and_algorithm_parameters']['initial_delay_ticks']
    else:row['method']='frozen_Evaluation'
    directory=D/definition['reader_output']
    if family in ('teacher','frozen50_100'):
        path=directory/source['attempt_id']/'case-reader-result.json'
        full=directory/source['attempt_id']/('independent-whole-TrainCal-reading.json' if family=='teacher' else 'independent-whole-Evaluation-reading.json')
    elif family.startswith('activity'):
        path=C/('p8-peer'+str(definition['reader_stage'])+'-aqua3060-01')/(source['attempt_id']+'-reading.json')
        full=directory/source['attempt_id']/'full-TrainCal-reading.json'
    elif family=='rewired_R2':
        path=directory/source['label']/'reading-status.json';full=directory/source['label']/'full-reading.json'
    else:
        path=C/'p8-peer711-aqua3060-01/verification.json';full=directory/'independent-whole-Evaluation-reading.json'
    row['expected_reader_status']=str(path);row['expected_full_reading']=str(full)
    try:
        if path.is_file():
            status=support.read(path);track(path);inner=status.get('reading',status)
            if family=='teacher':ready=status.get('complete') is True and inner.get('whole_TrainCal_semantics_read') is True
            elif family=='frozen50_100':ready=status.get('complete') is True and inner.get('whole_Evaluation_semantics_read') is True
            elif family.startswith('activity'):ready=status.get('complete') is True and inner.get('data_semantics_complete') is True
            elif family=='rewired_R2':ready=status.get('workflow_complete') is True and status.get('data_semantics_complete') is True
            else:ready=status.get('complete') is True and status.get('full_Evaluation_data_semantics_complete') is True
            if ready:
                result=support.read(full);track(full)
                if 'training' in result:
                    support.need(result['case_id']==row['case_id'] and result['whole_TrainCal_data_semantics_read'] is True,'same_closed_training_case')
                    row['scientific_metrics']=dict(training=result['training'],calibration=result['calibration'],
                        independent_Test_performed=False,native_cold_import_performed=False)
                else:row['scientific_metrics']=dict(Evaluation=result)
                row['full_reading_complete']=True;row['state']='independent_reading_complete'
            else:
                row['state']='reader_status_present_without_full_acceptance';row['reader_error']=status.get('error')
                if status.get('closed_case_accounted') is True and status.get('closed_negative_without_full_numeric_acceptance') is True:
                    row['closed_failure_or_partial_accounted']=True
        else:row['state']='waiting_for_existing_publication_or_reading'
        if node=='AQUA3060' and not row['full_reading_complete']:
            ident=source['native_identity'];expected=dict(pid=ident['pid'],creation_filetime=ident['creation_filetime'],job=ident['job_name'])
            observation=actors.actor(Path(source['origin_primary'])/'native-gate/process',expected,admission['native_limits'])
            row['native_actor_observation']=observation
        elif node!='AQUA3060':row['remote_live_process_not_queried_from_central_collector']=True
    except Exception:
        row['state']='snapshot_or_reader_evidence_needs_review';row['snapshot_error']=traceback.format_exc()[-8000:]
    return row


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,new_claims_created=False,new_reservations_created=False,
        full_goal_complete=False,all_original_jobs_complete=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        for name in ('Sources','Tables'):(OUT/name).mkdir()
        cache={};used={}
        def raw(path):
            if path not in cache:cache[path]=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path)
            return cache[path]
        def document(path):return json.loads(raw(path))
        def track(path,expected=None):
            record=support.record(path)
            if expected is not None:support.need(record==expected,'selected_metadata_file_bytes')
            used[str(path)]=record
        plan=document(P['configuration']);support.need(plan['kind']=='axone_bounded_audit_sources' and len(plan['managed'])==5,'declared_five_span_sources')
        context=C/'p8-reader607-context-frozen-01';proof=support.read(context/'verification.json')
        support.need(support.record(context/'verification.json')==P['context_proof'] and
            support.record(context/'owner.json')==P['context_owner'] and proof['complete'] is True and
            support.natural(support.read(context/'owner.json')),'qualified607_context')
        import p8_cohort_independent_reading as loader
        parent=loader.load_reader_context(context/'modules',proof['records'])
        managed=[managed_row(row,document,track,parent) for row in plan['managed']]
        signatures={r['span_ms']:r['source_targets'][0]['signature_sha256'] for r in managed};registry=[]
        for definition in plan['bindings']:
            binding=document(definition['workspace_path'])
            for source in source_rows(definition,binding):
                configuration=document(source['admission']['generated_config_workspace_path'])
                registry.append(snapshot_case(definition,source,configuration,signatures,track))
        required=[r for r in registry if r['required_in_original17']]
        support.need(len(registry)==19 and len(required)==17 and len({r['attempt_id'] for r in registry})==19,'all_original17_and_two_prior_teacher50_references')
        queued=plan['queued_Test200'];startup=C/'p8-peer634-aqua3060-01/verification.json'
        future=dict(attempt_id=queued['attempt_id'],span_ms=200,required_in_original17=False,additional_predeclared_queued_case=True,
            state='awaiting_actual_original616_first_start',native_identity=None,
            actual_identity_binding_and_full_reader_still_required=True,automatic_retry_allowed=False)
        document(queued['configuration'])
        if startup.is_file():
            start=support.read(startup);track(startup)
            if start.get('complete') is True:
                future.update(state='actual_start_seen_binding_publication_and_reader_required',native_identity=start['actual_Native'])
        test25=document(plan['accepted_Test25']);support.need(test25['complete'] is True and test25['span_ms']==25,'accepted_frozen_Test25')
        result=dict(kind='axone_bounded_interim_synthesis',schema_version=1,complete=True,utc_unix=time.time(),
            managed=managed,registry=registry,queued_Test200=future,accepted_Test25=test25,
            required_original17_total=17,required_original17_full_reading_complete=sum(r['full_reading_complete'] for r in required),
            required_original17_partial_or_failure_accounted=sum(r['closed_failure_or_partial_accounted'] for r in required),
            all_managed_physical_recipe_metadata_equal=len({r['physical_recipe_sha256'] for r in managed})==1,
            unmeasured_values_are_null_not_zero=True,new_model_executions=False,full_goal_complete=False)
        support.save(OUT/'Results.json',result)
        with (OUT/'Tables/managed-five-durations.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['span_ms','Train_state','Train_windows','valid_observations','delay_edits','maximum_abs_timing_error_s',
                'Cal_state','Cal_windows','threshold_model_units','original_execution_complete','Cal_lineage'])
            for r in managed:writer.writerow([r['span_ms'],r['training']['state'],r['training_windows'],r['training']['valid_observations'],
                r['training']['delay_edits'],r['maximum_absolute_timing_error_s'],r['calibration_state'],r['calibration_windows'],r['threshold'],
                r['original_execution_complete'],r['Cal_lineage']])
        with (OUT/'Tables/delays-and-residuals.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['span_ms','path','initial_tick','final_tick','change_ticks','timing_low_s','timing_high_s'])
            for r in managed:
                residuals=r['final_residuals']
                for n,d in enumerate(r['delays']):writer.writerow([r['span_ms'],d['path'],d['initial_tick'],d['final_tick'],d['change_ticks'],
                    residuals[n]['timing_low'] if residuals else None,residuals[n]['timing_high'] if residuals else None])
        with (OUT/'Tables/original-jobs.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream);writer.writerow(['attempt_id','family','span_ms','node','required_original17','state','full_reading_complete'])
            for r in registry:writer.writerow([r['attempt_id'],r['family'],r['span_ms'],r['execution_node'],r['required_in_original17'],r['state'],r['full_reading_complete']])
        lines=[]
        for r in managed:
            error='не измерено' if r['maximum_absolute_timing_error_s'] is None else format(r['maximum_absolute_timing_error_s']*1.e6,'.6g')
            lines.append('| '+str(r['span_ms'])+' | '+r['training']['state']+' | '+str(r['training_windows'])+' | '+
                str(r['training']['delay_edits'])+' | '+error+' | '+r['calibration_state']+' | '+str(r['calibration_windows'])+' | '+format(r['threshold'],'.17g')+' |')
        report='''# Промежуточная сводка пяти длительностей аксонного обучения

## Постановка и источники

Классификатор получает один исторический паттерн из M=4 импульсов.
Источник — стандартный генератор импульсов, при нерегулярной пачке
используются NDatasetMatrix и NPulseGeneratorTransit. Каждый путь получает
полный поток. Исследуются длительности 25, 50, 100, 200 и 480 мс при 20 кГц.
Потенциалы и пороги выражены в условных единицах модели.

Управляемый метод изменяет задержки по измеренным временным откликам.
Успешная синхронизация, подбор порога на Cal и распознавание на Test —
отдельные результаты. Сводка использует ранее принятые полные независимые
чтения. Дополнительно извлечены точные исходные и конечные задержки,
остатки временной ошибки и входные последовательности из сохранённых
отчётов и снимков модели. Все первичные трассы повторно не пересчитывались.

## Управляемое обучение

В таблице ошибка указана в микросекундах как максимальная абсолютная
граница временного остатка четырёх проверенных путей. Принятый допуск —
100 мкс. Отсутствие конечной оценки обозначено «не измерено».

| Длительность, мс | Train | Окон Train | Изменений задержек | Ошибка, мкс | Cal | Окон Cal | Порог, у.е. |
|---:|---|---:|---:|---:|---|---:|---:|
'''+ '\n'.join(lines)+'''

При 50 мс исходное наблюдение отклонено до обучающего изменения: источник
содержит четыре импульса, каждый терминал — пять. Конечная временная
ошибка не измерена. Калибровка законно завершилась после 17 окон с исходом
NoMeasuredGap; это не недостающие 34 окна и не обученный классификатор.

Для 25 мс сохранена существенная разница между фазой и полным исполнением:
исходный TrainCal495 завершился отказом cleanup. Его полное сохранённое
обучение из 14 окон независимо прочитано499; Cal выполнена отдельным
объявленным продолжением510 без повторного Train и принята511. Исходный
технический отказ не переписан как успешное завершение первоначального опыта.

Для остальных принятых Exact-условий сохранены конечные сертификаты
измерений и фактические изменения задержек. Exact означает выполнение
заданных временного и амплитудного допусков для этого условия. Он не означает
нулевой ошибки, универсального распознавания или гарантированной точности.
Проверенные исходные и конечные значения приведены в Tables и Results.json.

## Независимая классификация и незавершённые измерения

Завершённый Test25: TP=1, FP=2, FN=0, TN=254 на одной цели и 256 фиксированных
отрицательных примерах. Историческая панель из восьми примеров ошибок не
дала; повторный импорт целевой модели сохранил выходную волну и моменты
спайков. Исторический строгий критерий отсутствия ошибок на основном Test
не выполнен. Два FP сами по себе не устанавливают непригодность метода,
а фиксированная панель не задаёт универсальную вероятность ошибки.

В этой сводке отсутствующий Test не заменяется успешным Cal или нулём FP.
Test50/100/480 и единственный ранее поставленный в очередь Test200 сохраняют
исходные модели, пороги, входы и ограничения. Их текущие состояния отражены
в реестре; новые запуски, повторное обучение и калибровка не выполнялись.

## Локальные правила и проведение

Закрытые teacher50 и activity50 plastic/frozen остановились до обучающих
предъявлений на InvalidObservation. Это ограничивает допустимость исходного
проведения, а не измеряет сходимость локального правила. Отсутствие различий
plastic/frozen при нуле обучающих обновлений не доказывает эквивалентность
обучения. Остальные исходные локальные и R2-опыты остаются в реестре;
непрочитанные результаты не заменяются прогнозом.

Отдельный D4 и разбор765–767 показали повторное включение аксонной LT-зоны
после окончания входной пачки. Все 180006 выходных значений шести LT-трасс
воспроизведены и проверены независимо. Происхождение положительного
мембранного хвоста ещё требует отдельного разбора. Пятый аксонный импульс,
ложное распознавание и несколько ответов получателя — разные признаки.
Их нельзя объединять одним удалением событий. На полной Test25 панели
двух и более ответов получателя не обнаружено; два FP имеют разное число
терминальных событий. Подробные графики опубликованы в отдельных отчётах.

## Что остаётся до итогового аудита

Нужно учесть закрытие и независимое чтение исходных 17 опытов и отдельного
queuedTest200, сохраняя partial/failure и отсутствие измерений. Для Test200
реальная идентичность процесса формируется только при его первом старте;
до этого она не выдумывается. После фактического старта необходимы связанный
архивный протокол и полное чтение. Остальные 16 activity-условий, широкие
многополучательные матрицы и P7 не возобновляются.

Итоговый отчёт должен разделить ограничения проведения, локального правила,
классификации и исполнения; предложить конечные адресные доработки и
заранее зафиксированный независимый holdout для новой версии. Настройка
по просмотренному Test не допускается. Сравнение с дендритным обучением
отложено; точные общие входы сохраняются для последующего сопоставления.

## Данные выпуска

Results.json содержит точные входные binary64 и тики, исходные и конечные
задержки, временные остатки, статусы и контрольные суммы реализаций.
Tables содержит читаемые CSV. Source-manifest.json фиксирует все Gitblobs
и выбранные серверные файлы. Реестр является срезом на указанное время,
а не подтверждением завершения всех работающих процессов. Полный исходный
P8, P7 и текущая цель этим промежуточным отчётом не объявляются завершёнными.
'''
        report+='\nПолностью прочитано исходных опытов: '+str(result['required_original17_full_reading_complete'])+'/17.\n'
        (OUT/'Report.ru.md').write_text(report,encoding='utf-8')
        support.save(OUT/'source-manifest.json',dict(producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            Git_blobs=[dict(workspace_path=k,bytes=len(v),sha256=hashlib.sha256(v).hexdigest()) for k,v in cache.items()],
            selected_server_files=used,all_full_primary_traces_reprocessed=False))
        support.need(all(support.record(path)==record for path,record in used.items()) and
            all(support.record(context/'modules'/n)==r for n,r in proof['records'].items()),'selected_sources_unchanged')
        files,total=transport.inventory(OUT,32*1024**2,200)
        support.save(OUT/'manifest.json',dict(kind='axone_scientific_bounded_interim_report',schema_version=1,destination=DESTINATION,
            files=files,models_executed=False,full_goal_complete=False,full_P8_accepted=False))
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],managed_spans=5,
            required_original17_full_reading_complete=result['required_original17_full_reading_complete'],
            required_original17_partial_or_failure_accounted=result['required_original17_partial_or_failure_accounted'],
            all_managed_physical_recipe_metadata_equal=result['all_managed_physical_recipe_metadata_equal'],
            report_manifest=support.ref(OUT/'manifest.json'),results=support.ref(OUT/'Results.json'),output_bytes=total)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value);return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

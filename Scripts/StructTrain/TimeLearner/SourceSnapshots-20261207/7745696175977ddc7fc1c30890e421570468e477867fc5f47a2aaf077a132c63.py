from pathlib import Path
import os,json,datetime,hashlib,subprocess
T=Path(os.environ['TEMP']);P=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner')
def remote(n):return json.loads(json.loads((T/('tl-cycle-'+n+'-20261130.json')).read_bytes())['stdout'])
def control(n):
 d=T/(n+'-controls');return dict(commit=subprocess.check_output(['git','-C',str(d),'rev-parse','HEAD'],text=True).strip(),request_sha256=hashlib.sha256((d/'request.json').read_bytes()).hexdigest())
p=P/'GoalProgress-20261130-TwelveTests-RejectedWaves-Fleet.json';v=json.loads(p.read_bytes());rr=remote('M40-RR-terminal-and-next-declaration');v['new_search_control_runs']['Classic_Gen_Ns_round_robin_M40'].update(status='Train_terminal_budget_exhausted; full_audit_running_on_Win8',terminal=rr['terminal.json'],actual_parameters=rr['summary']['parameters'],summary_record=rr['summary_record'],closures={k:dict(all_processes_closed=x['all_processes_closed'],binding_sha256=x['binding']['sha256'])for k,x in rr['closures'].items()});v['Classic_Gen_Ns_geometry2_M40']=remote('M40-Classic-geometry2-actual-dispatch');v['Win14_full_Train_audits']=dict(control=control('Win14-NsGen-cap8-cap32-four-full-Train-audits-20261130-r2'),last_readback=remote('Win14-full-audits-r2-current'),new_Train=False,previous_pre_audit_field_error_retained=True);v['Win8_two_search_policy_full_Train_audits']=dict(control=control('M40-geometry2-Branch-and-roundrobin-Classic-full-audit-Win8-20261130'),last_readback=remote('Win8-policy-audits-current'),new_Train=False);rep=remote('Worker4-original-Ns-replay-current');v['six_Ns_archive_independent_replay']=dict(control=control('M40-six-Ns-original-Train-and-shared-SDK-independent-replay4-20261130'),last_readback=rep,new_Train=False);recovery=rep['rejected-waveform-publication-recovery.json'];v['rejected_Gen_waveforms'].update(status='all9 original native group figures and canonical bundle produced; final catalogue receipt independently recovered',publication_recovery=recovery,old_cache_reservation_recovery_pending=True,manual_visual_QA=dict(artifact='VisualQA-NsGen-RejectedBasins-20261130.json',figures_reviewed=4,figures_total=9));v['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
folder=Path('Y:/Nmsdk-StructTrainExpData/cache/timelearner/Ns-Gen-rejected-basin-waveforms-analysis4-20261130');notes={
 'stockgen-ns-classic-m40-20261130-group-000012.png':'First two source impulses have one visible combined maximum; later assigned maxima are separate. Original ambiguous assignment is consistent with the selected contract for this case.',
 'stockgen-ns-branch-m40-20261130-group-000024.png':'First two source impulses have one visible combined maximum; omissions change its amplitude and location. Their difference curves are not treated as isolated physical impulse responses.',
 'stockgen-ns-classic-m40-20261130-group-000030.png':'Input1 case has one combined early maximum, with distinct later maxima. The full/repeated responses agree visually.',
 'stockgen-ns-branch-m40-20261130-group-000032.png':'Full soma response still rises at the end of the 1.8 s recording; no closed maximum is observed. Clipped status is supported; no predicted peak is substituted.'}
rows=[]
for name,note in notes.items():
 f=folder/'figures'/name;rows.append(dict(cache_relative='cache/timelearner/'+folder.name+'/figures/'+name,bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),manually_viewed=True,axes_and_actual_stimulus_overlay_readable=True,native_units_not_claimed_as_SI=True,finding=note))
qa=dict(kind='timelearner_manual_native_waveform_visual_QA',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),primary_catalogue=recovery['catalogue'],source_jobs=recovery['receipt']['source_jobs'],views=rows,figures_reviewed=4,figures_total=9,remaining_views_unreviewed=True,criterion_changed=False,assigned_impulse_not_replaced_by_burst_maximum=True,physical_infeasibility_not_proven=True,source_observations_unchanged=True,scientific_verdict=None);(P/'VisualQA-NsGen-RejectedBasins-20261130.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2)+'\n','utf8')
p=P/'MeasuredNsSearchLimits-20261130.ru.md';s=p.read_text('utf8');s+='''
## Проверка четырёх исходных графиков

Для Gen просмотрены Classic group-000012 и group-000030, Branch
 group-000024 и конечный group-000032. В первых трёх случаях два ранних
импульса образуют одну видимую вершину; более поздние вершины различимы.
Полная и повторная полная реакции визуально совпадают. В конечной Branch
пробе потенциал всё ещё растёт на правой границе 1,8 с: максимум внутри
записи не получен. Эти четыре случая согласуются с отказами ambiguous
и clipped. Они не обосновывают ослабление правила закреплённого импульса
или вывод о физической недостижимости по всему допустимому пространству.

Вычитание omission-кривой показано как диагностическое вмешательство;
оно не объявляется отдельным изолированным ответом в нелинейной модели.
На рисунках используются фактический канал сомы и зарегистрированные
входные импульсы. Единицы модели не подменены предполагаемыми единицами SI.
[Ведомость визуальной проверки](VisualQA-NsGen-RejectedBasins-20261130.json)
содержит SHA рисунков. Прочие пять рисунков ещё не просмотрены.

Девять графиков и их первичные группы опубликованы во внешнем каталоге
`experiments/2026-11-30/Ns-Gen-rejected-basin-waveforms-20261130.json`.
Производный HTML находится на disk2tb в
`cache/timelearner/Ns-Gen-rejected-basin-waveforms-analysis4-20261130/index.html`.
Итоговую квитанцию пришлось восстановить после изменения метаданных SMB;
исходные группы и рисунки проверены повторно, расчёты модели не повторялись.
Прежняя ошибка и незавершённое освобождение cache reservation отмечены
отдельно; успешность всего первоначального worker не приписывается.

Round-robin Train уже закрылся с `maximum_sweeps_exhausted`, эпоха 47,
фактические L=[1,1,1,1], Ns=[1,1,1,1]. Полный аудит и Test ещё нужны;
совпадение со стартовыми параметрами само по себе не запрещает анализ
фактически возвращённого диагностического состояния. После закрытия
всех четырёх process-групп на M40 начат Classic geometry2 на том же runtime.
''';p.write_text(s,'utf8')
p=P/'FleetLoadAndAssignments-20261130.ru.md';s=p.read_text('utf8');s+='''
В следующем рабочем цикле опросы выполнены в10:35,10:44,10:55 и11:11UTC.
Новый срез и привязки находятся в
[checkpoint](GoalProgress-20261130-TwelveTests-RejectedWaves-Fleet.json).
M40 завершила round-robin; после проверки всех process-групп получила
Classic geometry2. Elder выполняет реальные реакции сохранённой пары
Classic Rs на общем runtime; .12 продолжает базовый контроль того же
runtime для geometry2. На .14 назначен полный аудит четырёх закрытых
Train cap8/cap32, на .8 — аудит двух новых вариантов поиска, на .4 —
независимое восстановление шести исходных Ns архивов и их связи с общим SDK.
Сборки и архивирование не выдаются за нативные научные расчёты.
''';p.write_text(s,'utf8');print('checkpoint bytes',len(encoded)if False else(P/'GoalProgress-20261130-TwelveTests-RejectedWaves-Fleet.json').stat().st_size)

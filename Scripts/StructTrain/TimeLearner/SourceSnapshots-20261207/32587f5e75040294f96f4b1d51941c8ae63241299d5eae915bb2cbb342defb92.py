from pathlib import Path
import os,json,datetime,hashlib,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');P=R/'Docs/StructTrain/TimeLearner'
def remote(n):return json.loads(json.loads((T/('tl-cycle-'+n+'-20261130.json')).read_bytes())['stdout'])
def controls(n):
 p=T/(n+'-controls');return dict(commit=subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip(),request_sha256=hashlib.sha256((p/'request.json').read_bytes()).hexdigest())
fleet=json.loads((T/'tl-fleet-cycle-20261130-final-cycle.json').read_bytes());t14=remote('Win14-new-actual-Test-current')['controller-terminal.json'];win14audit=remote('Win14-full-audits-r2-current')['terminal.json'];win8audit=remote('Win8-policy-audits-current')['terminal.json'];v=dict(kind='timelearner_goal_progress',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),previous_checkpoint='GoalProgress-20261130-TwelveTests-RejectedWaves-Fleet.json',full_goal_active=True,full_goal_complete=False,fully_closed_stages=[0],partial_stages=list(range(1,13)),user_worktree_untouched=True,Cpp_algorithm_changed_this_cycle=False,Cpp_revision='0d001c5cd3d658bd96c6d49efc3bcda8d4fcfdb8',matched_twelve_case_block_unchanged=dict(Train_closed=12,full_data_audits=12,confirmation_and_separate_frozen_Test=12,exact_training_certificates=0,independent_holdout=False),
 Win14_four_Train_audits=dict(control=controls('Win14-NsGen-cap8-cap32-four-full-Train-audits-20261130-r2'),terminal=win14audit,full_primary_data_audits=4,actual_models_projected=4,previous_failed_pre_audit_field_lookup_preserved=True),
 M40_Branch_geometry2_and_Classic_roundrobin_Train_audits=dict(control=controls('M40-geometry2-Branch-and-roundrobin-Classic-full-audit-Win8-20261130'),terminal=win8audit,full_primary_data_audits=2,actual_models_projected=2,full_original_Train_primary_archival_pending=True),
 Classic_Ns_Gen_cap32_Win14_actual_Test=dict(control=controls('classic-nsgen-cap32-win14-actual-test-20261130'),source=remote('Win14-Classic-cap32-actual-Test-source'),terminal=t14,source_Train_outcome='invalid_observation',protocol='historical_same_matrix',independent_holdout=False,spike_timing_review_pending=True,full_primary_archival_and_all8_figures_pending=True,dispatch_registration_did_not_count_later_native_calls=True),
 Branch_Ns_Gen_cap32_Win14_actual_Test=dict(control=controls('branch-nsgen-cap32-win14-actual-test-20261130'),dispatch=remote('Win14-Branch-cap32-actual-Test-dispatch'),source=remote('Win14-Branch-cap32-actual-Test-source'),status='native_model_process_observed_live_in_last_fleet',new_Train=False),
 Branch_Ns_Gen_geometry2_Win8_actual_Test=dict(control=controls('branch-nsgen-geometry2-win8-actual-test-20261130'),last_phase_snapshot=remote('Win8-new-actual-Test-current'),status='native_model_process_observed_live_in_last_fleet',new_Train=False,dispatch_registration_did_not_count_later_native_calls=True),
 Jump12_same_runtime_baseline_geometry2_audits=dict(control=controls('Jump12-ClassicNs-baseline-geometry2-pair-full-audit-20261130'),last_readback=remote('Jump12-pair-audits-current'),status='live_controller_observed_in_last_fleet',minimum_free_GiB=32,new_Train=False),
 six_original_Ns_archive_replay=dict(control=controls('M40-six-Ns-original-Train-and-shared-SDK-independent-replay4-20261130'),last_readback=remote('Worker4-original-Ns-replay-current'),status='live_controller_observed_in_last_fleet',new_Train=False),
 fleet=dict(UTC=fleet['UTC'],priority=fleet['priority_order'],workers=[dict(name=x['name'],activity=x['activity'],native_processes=x['native_processes'],build_processes=x['build_processes'],cpu_percent=x['observation']['cpu']['busy_percent'],free_disk_bytes=x['observation']['disk']['free_bytes'],free_RAM_bytes=x['observation']['memory']['available_bytes'],live_controllers=[dict(directory=r['directory'],pid=r['pid'])for r in x['observation']['live_recorded_controllers']],disk_floor_satisfied=x['disk_floor_satisfied'])for x in fleet['workers']],poll_interval_active_minutes=[10,15],live_process_observation_not_an_SDK_admission_or_reservation=True),
 remaining_next=['Validate spike timing, archive and render all8 Classic cap32 Test responses','Finish Branch cap32 and Branch geometry2 actual Tests; compare only matched runtimes','Finish same-runtime Jump12 pair data audits and actual Tests','Finish independent six Ns primary and shared-SDK byte closure','Review remaining five rejected waveform exhibits','Close the complete stages1–12 scope, legacy/historical replay and mandatory mode matrix; update DOCX v6 without replacing experiments'])
name='GoalProgress-20261130-NewVariantAudits-ActualTests.json';(P/name).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
p=P/'MeasuredNsSearchLimits-20261130.ru.md';s=p.read_text('utf8');s+='''
## Новые закрытые аудиты и первый Test расширенного бюджета

Полные аудиты четырёх Win14 Train cap8/cap32 и двух M40-вариантов
Branch geometry2 / Classic round-robin завершены. Фактические модели
спроецированы в DATA; неудачное обучение не получило сертификата.

Classic Ns/Gen cap32 на .14 прошёл нативный перенос, восемь базовых проб,
реальное подтверждение порога и отдельный Test. Confirmation и Test дали
1 TP / 4 FP / 0 FN / 3 TN при пороге 0,012765548843211696. Train остался
`invalid_observation`; его фактические L=[45,1,1,1], Ns=[1,1,1,1].
Это не свидетельство улучшения от большего бюджета. Для причинного
сравнения на .14 ещё требуется Test её cap8 модели; сравнение с M40
само по себе не изолирует единственный фактор. Анализ времени спайка,
полная публикация первичных данных и восемь графиков нового Test ещё нужны.
Высокий исходный порог 100 дал 0 TP / 0 FP / 1 FN / 7 TN; молчание
не интерпретируется как рабочая детекция.

На .14 далее начат реальный Test Branch Ns/Gen cap32, на .8 продолжается
Branch geometry2. На .12 завершился базовый Train и начат полный аудит
пары baseline/geometry2, рассчитанной на одном runtime. Нативные расчёты
не повторяются из-за задержек наблюдения или ошибок оформления данных.
[Последний срез](GoalProgress-20261130-NewVariantAudits-ActualTests.json)
сохраняет отдельные исходы, полные SHA и незавершённые приёмки.
''';p.write_text(s,'utf8')
p=P/'CurrentStatus-20261130.ru.md';s=p.read_text('utf8');pos=s.find('\n');s=s[:pos]+'\n\nПозднейший срез: [новые аудиты и реальные Test](%s).\nЧетыре Win14 и два M40 пакета прошли полный аудит; Classic Ns/Gen\ncap32 на .14 дал1TP/4FP/0FN/3TN. Сходимость не подтверждена.\n'%name+s[pos:];p.write_text(s,'utf8')
p=P/'FleetLoadAndAssignments-20261130.ru.md';s=p.read_text('utf8');s+='\nСрез11:42UTC: все6 исполнителей заняты,4 нативных процесса\n(Elder, M40, .14, .8),2 контроллера аудита (.12, .4).\nНа .12 свободно117,3ГиБ, минимальный предел32ГиБ соблюдён.\n[Привязки текущих заданий](%s).\n'%name;p.write_text(s,'utf8')
assert [r['terminal']['counts']for r in t14['stages']if r['phase']in ['confirmation','frozen-test']][0]['TP']==1
assert v['partial_stages']==list(range(1,13))and not v['full_goal_complete'];print('new compact checkpoint', (P/name).stat().st_size,'bytes')

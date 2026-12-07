from pathlib import Path
import json,os,datetime
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');B=R/'Docs/StructTrain/TimeLearner';T=Path(os.environ['TEMP']);now=datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(n):
 v=json.loads((T/n).read_bytes());return json.loads(v['stdout'])if type(v)is dict and 'stdout'in v else v
p=B/'GoalProgress-20261130-SearchFactorResults-ModeAdmission.json';v=json.loads(p.read_bytes());v['UTC']=now;v['Cpp_algorithm_changed']=False;v['same_Cpp_revision_new_Win14_SDK_deployed']=True
v['matched_normalization_block'].update(cold_Train_terminal=11,full_Train_audits_complete=11,actual_recognition_and_confirmation_complete=10,full_Train_audits_running=0,Branch_Ns_PSI25_recognition_confirmed_live=False,Classic_Ns_PSI25_recognition_confirmed_live=False,Classic_Ns_PSI25_Train_confirmed_live=False,Branch_Ns_Gen_recognition_confirmed_live=False,Branch_Ns_PSI25_Train_confirmed_live=False,Classic_Ns_PSI10_Train_confirmed_live=False,Branch_Ns_PSI10_Train_confirmed_live=True,Classic_Ns_PSI10_recognition_running=True,other_Ns_PSI_cases_not_yet_started=[])
b=v['Branch_Ns_PSI25'];b.update(recognition_pending=False,recognition_complete=True,recognition_closed_readback=read('timelearner-BranchNsPSI25-final-20261130.json'),actual_confirmation_and_frozen_audit_and_timing=read('tl-cycle-branchpsi25-test-audit-20261130.json'),recognition_full_archive=read('tl-cycle-win8-archive10-progress-20261130.json')['terminal.json'],recognition_archive_control_commit='476173b3fdefb17688aa69ef6b2e5bf524c9f3dc',recognition_archive_request_sha256='dff9fa787151ed3274771fa95a657dba50853c9cac0d1544771af905789172a6',recognition_full_primary_archive_pending=False,target_spike_before_last_input_seconds=.2215,full_pattern_recognition_proven=False,recognition_complete_windows=8)
a=read('tl-cycle-audit11-terminal-20261130.json')['terminal.json'];c=v['Classic_Ns_PSI10'];c.update(native_confirmed_live=False,training_outcome='budget_exhausted',Train_terminal=read('tl-cycle-classic11-origin-r2-20261130.json'),actual_model_epoch=24,model_revision=a['model_revision'],parameters=[dict(length=l,synapses=n,resistance=86000000)for l,n in zip([1,1,26,1],[1,1,4,1])],full_primary_audit_passed=True,full_audit=a,audit_control_commit='c4cb2121a048ff99a8d95259d1b1fb8b008ee293',audit_request_sha256='a8024875c41bd466db1a0928982516ac548b62428b02a09b1a8fba6ff10a8291',recognition_dispatched=read('tl-cycle-classic11-win8-recognition-dispatch-20261130.json'),recognition_job='classicns-psi10-m40-win8-diagnostic-recognition-20261130',recognition_complete=False,recognition_current_readback=read('tl-cycle-win8-classic11-phase-20261130.json'),source_Train_full_archive_pending=True)
c['current_readback']=c['Train_terminal'];v['Branch_Ns_PSI10'].update(Train_dispatched=True,native_preflight_verified=True,native_confirmed_live=True,current_readback=read('tl-cycle-m40-branch12-current-20261130.json'),dispatch=read('timelearner-M40-PSI10-next-dispatch-20261130.json')['next_dispatch'])
v['Win14_SDK0d_preparation'].update(build_success_confirmed=True,scientific_worker_admitted=True,build_completed_UTC='2026-11-30T08:01:03+00:00',closed_build_production_audit_passed=True,native_cli_checked=True,runtime_manifest=dict(path='C:/Projects/TimeLearnerWorker/jobs/win14-sdk-tl0d-closed-audit-20261130/Console-runtime.json',size=20890,sha256='4d0e93cfe94f70dcad614f681c50bf65de6b0a36119a90053096ff2da7602f38'),runtime_fingerprint='6df112a61bfcc7cb3ad6b82853f5bd1aa1b76859f9e281d415152dde52fd2908',closed_build_audit_control_commit='db0104f7dfe6983a104cb5957d85df7d220d0404',closed_build_audit_request_sha256='3d5d01e861cc56e59e00f7bd728e3381f8c1fa86cf748956c01f0a787a14b25e')
v['Win14_NsGen_platform_and_candidate_cap_queue']=dict(job='win14-nsgen-platform-and-cap32-20261130-r2',control_commit='b67735b80d69e9ff48068e2722bd5c50749f900f',request_sha256='868d8d82b6d8f07739d41dcd2fb009112e3eca92650570f3a233aceb8b895d9a',current=read('tl-cycle-win14-queue-current-20261130.json'),in_matched_12_case_block=False,sequence=['Classic-cap8','Branch-cap8','Classic-cap32','Branch-cap32'],whole_controller_memory_bytes=12*1024**3,native_memory_bytes=8*1024**3,first_resource_admission_failure_retained=True,all_four_full_primary_audits_pending=True)
v['new_search_policy_cases_native_started']=True;v['Jump12_Classic_Ns_Gen_geometry2']=dict(dispatch=read('tl-cycle-jump12-geometry2-dispatch-20261130.json'),preflight=read('tl-cycle-jump12-first-preflight-20261130.json'),source_code='466cd421783e11753b544e2fd92c1b24d5e7fc86',factor='maximum_n0_length_proposals=2',same_effective_cold_graph_as_original_Rs_control=True,Native_Ns2_control_passed=True,minimum_disk_free_bytes=32*1024**3,belongs_to_matched_12_case_block=False,comparison_with_M40_requires_runtime_control=True)
e=v['Elder_original_quota_matrix'];e.update(controller_live=False,execution='completed',all_six_Train_closed=True,all_native_groups_closed=True,full_primary_audit_pending=True,independent_reader_job='Elder-closed-quota-six-full-primary-audit-20261130-r3',independent_reader_control_commit='199518d49443fba0cfdf18eb461535b269887b44',independent_reader_request_sha256='fa4d7fc881d0add758f5d6635ce65e19b754b90d920c9926afbe2b4e11288823',independent_reader=read('tl-cycle-elder-audit-progress-20261130.json'),root_disk_free_GiB_approx=4.2,new_native_jobs_not_assigned_for_disk_capacity=True,analysis_outputs_on_disk2tb=True,initial_reader_path_failures_retained=True)
v['Worker4_current_Console_runtime_inventory']=read('tl-cycle-worker4-runtime-20261130.json');v['Worker4_current_Console_runtime_inventory']['runtime-candidates.json']={k:x for k,x in v['Worker4_current_Console_runtime_inventory']['runtime-candidates.json'].items()if k!='candidates'};v['Worker4_current_Console_runtime_inventory']['scientific_worker_admitted']=False
v['galleries']['Branch_Ns_PSI25_Linux4']=read('tl-cycle-worker4-gallery10-current-20261130.json');v['galleries']['Classic_Ns_PSI25_Linux4']=dict(dispatch=read('tl-cycle-M40-ClassicNsPSI25-independent-Soma-LT-gallery4-20261130-dispatch-20261130.json'),complete=False)
fleet=read('timelearner-fleet-current-20261130.json');v['fleet_load']=fleet;v['fleet_poll_policy']=dict(at_every_active_cycle=True,approximate_active_interval_seconds=[600,900],production_module='Scripts.StructTrain.TimeLearner.fleet_status',no_app_automation_created=True,no_meaningless_deterministic_repeats=True)
v['next_actions']=['Observe the original M40 Branch Ns PSI10 Train and Win8 Classic Ns PSI10 recognition; never relaunch live jobs.','Finish the four-case Win14 current-SDK platform/candidate-budget queue; independently audit the already closed Classic cap8.','Read the Jump12 geometry2 search history and actual factor activation after closure; keep cross-runtime comparison qualified.','Finish Elder six-case immutable primary audits using disk2tb; recover capacity before new native assignments.','Admit the provided Worker4 SDK/current runtime before assigning new native models; use approved /home/user/Nmsdk rather than cloning a second project.','Finish all primary archives, missing all8 Soma/LT galleries, and actual manual visual QA.','Continue full remaining stages1–12, mode/lifecycle/storage/export/search/physics/fault/migration documentation acceptance; this12-case block does not replace them.','Maintain Classic/Branch algorithm documents under GOST and all33 review comments after scientific evidence stabilizes.']
assert v['full_goal_active']and not v['full_goal_complete']and v['fully_closed_stages']==[0] and v['partial_stages']==list(range(1,13))
p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
# Replace the current introduction; preserve explicitly labelled previous evidence.
p=B/'CurrentStatus-20261130.ru.md';s=p.read_text('utf8');a=s.index('Последнее дополнение');b=s.index('Срез серверов',a);new='''Последнее дополнение, 09:10 UTC: в текущем блоке из 12 условий закрыты
11 Train, 11 полных аудитов первичных измерений и десять комплектов
подтверждения порога / отдельного frozen Test. Classic Ns/PSI10 завершился
по бюджету: 372 предъявления, 1 339 572 отсчёта, эпоха24,
L=[1,1,26,1], Ns=[1,1,4,1]. Его полный аудит прошёл на .4;
фактическая модель передана на .8, настоящий Test выполняется.
Последнее условие блока, Branch Ns/PSI10, выполняет Train на M40.

Branch Ns/PSI2,5 завершил оба Test: 1 TP / 3 FP / 0 FN / 4 TN.
Полные окна и неизменность модели подтверждены. Целевой выход предшествует
последнему входу на221,5мс, поэтому распознавание полного паттерна этим
не доказано. Все6763 файла комплекта распознавания сохранены во внешнем
архиве, независимо восстановлены на .4; построены Soma/LT-реакции всех8
паттернов. Ручной просмотр новой галереи ещё открыт.

Новый SDK .14 с Pulse0d собран, прошёл production-аудит закрытой сборки
и проверку настоящего CLI. На нём работает отдельная очередь
Classic/Branch Ns/Gen с локальными бюджетами8/32. Первый Classic cap8
закрыл Train с `budget_exhausted`; его полный аудит ещё нужен. Эти четыре
условия являются платформенными и бюджетными контролями, не дополнительными
строками основного блока12. На .12 начата проверка предложений соседних
длин Classic Ns/Gen: исходный граф и положительный контроль Ns=2 подтверждены,
Train выполняется, минимум32ГиБ свободного места задан в runner.

Последняя проверка загрузки подтвердила работу всех6 машин: M40, .14,
.8 и .12 выполняют нативные расчёты; Elder анализирует шесть закрытых Train
прежней ревизии, .4 строит недостающие графики. На Elder около4,2ГиБ
свободного системного диска: анализ пишет на disk2tb; новые нативные задания
пока не назначаются. Регулярная проверка включена в правила проекта,
[ведомость загрузки](FleetLoadAndAssignments-20261130.ru.md).

Текущая цель этапов0–12 сохраняется полностью. Формально принят только
этап0. Остальные этапы требуют общей приёмки; новых закрытых этапов
этими опытами не объявляется. [Полные квитанции и остатки](GoalProgress-20261130-SearchFactorResults-ModeAdmission.json).

Ниже сохранены предыдущие срезы дня; состояние выполнения выше актуальнее.

''';s=s[:a]+new+s[b:];p.write_text(s,'utf8')
# Keep past dated sections, update only current mode coverage.
p=B/'ModeMatrixReadiness-20261130.ru.md';s=p.read_text('utf8');a=s.index('Срез 30.11');b=s.index('## Предыдущие срезы',a);s=s[:a]+'''Срез30.11,09:10UTC: Classic/Branch × Ns/Rs × Gen/PSI2,5/PSI10
содержит12 условий. Закрыты11 Train и11 независимых полных аудитов;
десять моделей прошли реальные confirmation8 и frozen Test8. Branch
Ns/PSI2,5 дал1TP/3FP/4TN, с целевым выходом за221,5мс до последнего
импульса. Classic Ns/PSI10 проходит Test; Branch Ns/PSI10 ещё обучается.

Общая матрица выполняется частями. Главные остатки:

1. Допуск C-trim, сочетаний торможения, управления и оставшихся физических
   профилей/частот. Четыре PostTune fixture и48 транзакций не заменяют
   научные опыты M=4/480мс и не закрывают весь этап8.
2. Раздельная оценка фактических остановленных моделей, сходимости и
   целевого ответа после всего паттерна. Досрочный TP не доказывает
   необходимость всех четырёх импульсов. Exact и8/8 не требуются для
   продолжения матрицы.
3. Продолжение адресных изменений алгоритма поиска. На .12 запущена
   Classic Ns/Gen geometry2; её нативные исходный и Ns2 графы проверены.
   Сравнение с M40 требует учёта другого runtime. Branch geometry2 и
   Classic round-robin подготовлены, их собственные Train ещё нужны.
4. Покрытие исполнителей. SDK .14 с Pulse0d собран, проверен и рассчитывает
   отдельные платформенные / budget-контроли Classic/Branch cap8/32.
   На .4 восстановлен полный7135-файловый архив runtime, но перенос
   текущего нативного SDK ещё не допущен. Elder закончил прежние6 Train
   другой ревизии и занят их полным анализом на disk2tb; его системному
   диску требуется освобождение перед новыми нативными заданиями.
5. Полные архивы, недостающие8-паттерновые Soma/LT-графики и ручная
   визуальная проверка всех выпущенных научных результатов. Они идут
   параллельно следующим допущенным опытам.

Загрузка всех6 машин проверяется в каждом активном цикле и примерно
каждые10–15минут длительной работы. Отдельно учитываются настоящий Train,
Test, сборка и анализ; низкая общая загрузка CPU сама по себе не является
простоем исполнителя. [Квитанции](GoalProgress-20261130-SearchFactorResults-ModeAdmission.json),
[назначения](FleetLoadAndAssignments-20261130.ru.md).

'''+s[b:];p.write_text(s,'utf8')
p=B/'MatchedNormalizationMatrix-20261130.ru.md';s=p.read_text('utf8');s=s.replace('Полный аудит завершён; позиции [199,199,27,1], Ns=[1,1,2,1]; на .8 работает контроллер распознавания фактической модели','Полный аудит; оба Test:1 TP / 3 FP / 4 TN; целевой выход досрочен на221,5мс. Позиции [199,199,27,1], Ns=[1,1,2,1]');s=s.replace('Оба построения подтверждены, настоящий Train выполняется на M40 | Исходный граф совпал с Rs-контролем; Ns=2 изменяет реальный граф; конечное состояние ещё нужно','Один проход закрыт: `budget_exhausted`,372 предъявления / 1 339 572 отсчёта | Полный аудит завершён; L=[1,1,26,1], Ns=[1,1,4,1], эпоха24; настоящий Test идёт на .8');s=s.replace('Подготовлено, ещё не запущено | Объявление и production validation завершены; собственные нативные построения и Train ещё нужны','Оба построения подтверждены, Train идёт на M40 | Исходный граф совпал с Rs-контролем, Ns=2 изменяет фактическую группу; конечный результат ещё нужен');s=s.replace('нативные построения и Train ещё не выполнялись. Исходные графы, физика,','для M40 их нативные построения и Train ещё не выполнялись. Отдельное\nобъявление Classic geometry2 запущено на .12: оба native preflight прошли.\nЭтот исполнитель имеет другой runtime; чистое однофакторное сравнение\nс M40 не заявляется. Исходные графы, физика,');p.write_text(s,'utf8')
p=B/'FrozenRecognitionResults-20261130.ru.md';s=p.read_text('utf8');needle='| Classic Rs PSI2,5,16 восстановлений';a=s.index(needle);s=s[:a]+'| Branch Ns PSI2,5, M40→.8,2000Гц, текущий Pulse0d | `invalid_observation`, epoch11 | Оба1TP/3FP/0FN/4TN; TP за221,5мс до последнего входа | Выполнен минимальный критерий; полный паттерн не подтверждён |\n'+s[a:];a=s.index('## Classic Gen');s=s[:a]+'''## Branch Ns PSI2,5: новое закрытое распознавание

Подтверждение порога и отдельный frozen Test завершились по1TP/3FP/0FN/4TN.
Порог —0,05516040498049096; фактический model revision —
`1d78b52b7da26c16f122c21460c53412af441824167e41d44d1751a0825d3b82`.
Оба комплекта независимо перепроверены production-аудитором по их
сохранённым `native/job.json`; исходные данные не менялись. Целевой
спайк зарегистрирован в0,2685с, последний вход —0,490с. Это221,5мс
до завершения паттерна. Исход `invalid_observation` обучения сохранён;
сертификата сходимости и независимого holdout нет.

Полный комплект распознавания —6763 файла,2074966487Б до сжатия,
118213728Б XZ. Каталог во внешнем архиве:
`experiments/2026-11-30/M40-BranchNs-PSI25-Win8-actual-frozen-Test-20261130.json`.
На .4 восстановлены и проверены все файлы, построены8 Soma/LT-реакций.
Кэш —`/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/M40-BranchNsPSI25-independent-Soma-LT-gallery4-20261130/index.html`.
Ручной просмотр новой галереи ещё не завершён.

'''+s[a:];p.write_text(s,'utf8')
# Compact repeatable host-load evidence, no primary/model payload in Git.
roles={'Elder':'Полный аудит шести закрытых Train прежней ревизии; выходы на disk2tb','M40':'Train Branch Ns PSI10 основной матрицы','Win14':'Платформенные / budget-контроли Ns Gen; Classic cap8 закрыт, Branch cap8 выполняется','Win8':'Реальное распознавание фактической Classic Ns PSI10 модели','Jump12':'Train Classic Ns Gen geometry2; исходный граф и Ns2 проверены','Worker4':'Независимое восстановление и графики Classic Ns PSI2,5; Branch Ns PSI2,5 уже построены'}
rows=[]
for r in fleet['workers']:
 o=r['observation'];rows.append('| '+r['name']+' | '+roles[r['name']]+' | '+format(o['cpu']['busy_percent'],'.1f')+'% | '+format(o['disk']['free_bytes']/1024**3,'.1f')+' |')
s='''# Регулярная проверка загрузки TimeLearner

Проверенный срез —'''+fleet['UTC']+'''. Все6 исполнителей доступны через jump host.
Команда `python -B -m Scripts.StructTrain.TimeLearner.fleet_status --output <file>`
ничего не запускает и не останавливает. Она читает CPU/RAM/диск,
реальные процессы и живых владельцев заданий. Успешный опрос не является
допуском SDK, резервированием ресурсов или научным verdict.

| Машина | Назначение | Общий CPU, короткая проба | Свободный диск, ГиБ |
|---|---|---|---|
'''+ '\n'.join(rows)+'''

Проверять в начале каждого активного рабочего цикла и примерно каждые
10–15минут длительной работы, а также после завершения задания или
восстановления связи. При освобождении назначать полезный допущенный
расчёт по приоритету Elder, M40, .14, .8, .12, .4. Не повторять
детерминированные модели ради загрузки. Временные опросы не накапливать
в Git: сохранять компактный значимый срез и привязки заданий в checkpoint.

Нативные модели в основном используют одно ядро. Невысокий общий процент
CPU не доказывает простой. Учитывать отдельно Train, Test, build и анализ;
свободные ядра не заменяют проверки RAM, reservation и неизменности runtime.
На Elder системный остаток около4,2ГиБ ограничивает новые расчёты: текущий
анализ пишет на disk2tb и ограничен32МиБ новых локальных метаданных.
На .12 runner удерживает минимум32ГиБ; наблюдалось около119ГиБ свободно.

Полные commit SHA, запросы, bindings и явные незавершённые приёмки:
[текущий checkpoint](GoalProgress-20261130-SearchFactorResults-ModeAdmission.json).
''';(B/'FleetLoadAndAssignments-20261130.ru.md').write_text(s,'utf8')
print(json.dumps(dict(checkpoint_bytes=p.stat().st_size,UTC=now,matched_conditions=12,Train_closed=11,primary_audits=11,actual_frozen_Test=10,fully_closed_stages=v['fully_closed_stages']),ensure_ascii=True))

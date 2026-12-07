from pathlib import Path
import os,json,datetime
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');B=R/'Docs/StructTrain/TimeLearner';T=Path(os.environ['TEMP'])
def read(n):
 v=json.loads((T/n).read_bytes());return json.loads(v['stdout'])if type(v)is dict and 'stdout'in v else v
p=B/'GoalProgress-20261130-SearchFactorResults-ModeAdmission.json';v=json.loads(p.read_bytes());v['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();m=v['matched_normalization_block'];m.update(actual_recognition_and_confirmation_complete=11,Classic_Ns_PSI10_recognition_running=False);c=v['Classic_Ns_PSI10'];c.update(recognition_complete=True,recognition_owner_closed=True,recognition_closed_readback=read('tl-cycle-win8-classic11-final-20261130.json'),recognition_production_audit_and_timing=read('tl-cycle-classic11-complete-audit-timing-20261130.json'),recognition_full_primary_archival_pending=True,recognition_archive_dispatch=read('tl-cycle-classic11-full-recognition-archive-dispatch-20261130.json'),recognition_archive_job='classicns-psi10-m40-win8-primary-20261130',full_pattern_recognition_proven=False,target_spike_before_last_input_seconds=.215);v['galleries']['Classic_Ns_PSI25_Linux4'].update(complete=True,result=read('tl-cycle-worker4-classic9-gallery-20261130.json'));v['Elder_original_quota_matrix']['independent_reader']=read('tl-cycle-elder-six-audit-current2-20261130.json');v['Classic_Gen_full_Train_archive']['independent_production_reader_dispatch']=read('tl-cycle-Jump12-ClassicRsGen-archived-Train-native-audit4-20261130-dispatch-20261130.json');v['Classic_Gen_full_Train_archive']['independent_production_reader_completed']=False;v['next_actions'][0]='Observe the original M40 Branch Ns PSI10 Train; collect it after genuine closure. Finish the archive of the already closed Win8 Classic Ns PSI10 confirmation/frozen Test, then build its all8 figures.';assert v['fully_closed_stages']==[0]and v['partial_stages']==list(range(1,13));p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
p=B/'CurrentStatus-20261130.ru.md';s=p.read_text('utf8');s=s.replace('Последнее дополнение, 09:10 UTC','Последнее дополнение, 09:20 UTC').replace('11 Train, 11 полных аудитов первичных измерений и десять комплектов','11 Train, 11 полных аудитов первичных измерений и 11 комплектов');s=s.replace('фактическая модель передана на .8, настоящий Test выполняется.','фактическая модель прошла на .8 подтверждение порога и отдельный Test:\nоба1TP/3FP/0FN/4TN, целевой выход предшествует последнему импульсу\nна215мс. Исход обучения по бюджету сохранён; Exact не подтверждён.');s=s.replace('научный допуск этой сборки ещё не подтверждён.','научный допуск этой сборки ещё не подтверждён.');s=s.replace('потому что','потому что');p.write_text(s,'utf8')
p=B/'ModeMatrixReadiness-20261130.ru.md';s=p.read_text('utf8').replace('Срез30.11,09:10UTC','Срез30.11,09:20UTC').replace('десять моделей прошли реальные confirmation8 и frozen Test8','11 моделей прошли реальные confirmation8 и frozen Test8').replace('Ns/PSI10 проходит Test; Branch Ns/PSI10 ещё обучается.','Ns/PSI10 также дал1TP/3FP/4TN в обоих Test, с целевым выходом\nза215мс до последнего импульса. Branch Ns/PSI10 ещё обучается.');p.write_text(s,'utf8')
p=B/'MatchedNormalizationMatrix-20261130.ru.md';s=p.read_text('utf8').replace('Полный аудит завершён; L=[1,1,26,1], Ns=[1,1,4,1], эпоха24; настоящий Test идёт на .8','Полный аудит; L=[1,1,26,1], Ns=[1,1,4,1], эпоха24; оба Test:1 TP / 3 FP / 4 TN, целевой выход досрочен на215мс');p.write_text(s,'utf8')
p=B/'FrozenRecognitionResults-20261130.ru.md';s=p.read_text('utf8');needle='| Classic Rs PSI2,5,16 восстановлений';a=s.index(needle);s=s[:a]+'| Classic Ns PSI10, M40→.8,2000Гц, текущий Pulse0d | `budget_exhausted`, epoch24 | Оба1TP/3FP/0FN/4TN; TP за215мс до последнего входа | Выполнен минимальный критерий; полный паттерн не подтверждён |\n'+s[a:];a=s.index('## Classic Gen');s=s[:a]+'''## Classic Ns PSI10: закрыт одиннадцатый Test основного блока

Реальный порог0,03723513437208162 подтверждён расчётом, затем выполнен
отдельный frozen Test. Оба дали1TP/3FP/0FN/4TN, восемь полных окон,
модель и порог не менялись. Целевой спайк предшествует последнему
импульсу на215мс. Final revision —
`87fb5299840c3ad2e45ae6cd36715cf0f5cd98059ade3da8da20af731392f7e6`.
Независимый production-аудит обоих комплектов и проверка времён выполнены;
исходные job/execution/evaluation/trials проверены до и после чтения.
Полная архивация этих прогонов запущена, её завершение и новая галерея
ещё требуют подтверждения. Этот результат не отменяет `budget_exhausted`
Train и не создаёт сертификата Exact или доказательства необходимости
всех четырёх импульсов.

'''+s[a:];p.write_text(s,'utf8')
p=B/'FleetLoadAndAssignments-20261130.ru.md';s=p.read_text('utf8');s+='''
После этого среза .8 завершила Test Classic Ns PSI10 и получила задачу
его полной архивации. На .4 завершена также галерея Classic Ns PSI2,5;
следом запущен полный production-аудит ранее восстановленного7135-файлового
архива исходного Classic Rs/Gen Train. Исходный опыт не повторяется.
''';p.write_text(s,'utf8')
print(json.dumps(dict(UTC=v['UTC'],conditions=m['conditions'],Train=m['cold_Train_terminal'],audits=m['full_Train_audits_complete'],actual_Test=m['actual_recognition_and_confirmation_complete'])))

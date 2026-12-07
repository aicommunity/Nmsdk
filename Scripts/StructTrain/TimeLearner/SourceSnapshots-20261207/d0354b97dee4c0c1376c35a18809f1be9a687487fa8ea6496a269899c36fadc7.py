from pathlib import Path
import os,json,datetime
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner';T=Path(os.environ['TEMP'])
def read(n):
 r=json.loads((T/(n+'.json')).read_bytes());assert r['rc']==0;return json.loads(r['stdout'])
cp=dict(kind='timelearner_saved_Rs_fourth_reset_control_progress',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),goal_complete=False,accepted_stages=[0],source_commit='78a95aff906d1099d9a02edab8f8a414a4e2a53c',native_result_pending=True,training_performed=False,threshold_selected=False,servers={})
for ip,j in [('12','rs-fourth-reset-candidate12-20261130'),('17','rs-fourth-reset-baseline17-20261130')]:
 r=read('tl-cycle-Rs-fourth-reset-first-status-'+ip+'-20261130');assert r['protocol-tests.json']['testsRun']==8 and r['protocol-tests.json']['successful']and not r['protocol-tests.json']['skipped'];dispatch=read('tl-cycle-'+j+'-dispatch-20261130');cp['servers'][ip]=dict(job=j,dispatch=dispatch,readback=r,source_code_scope='isolated Python actor; frozen SDK/runtime unchanged')
cp['already_completed_galleries']={ip:read('tl-cycle-Rs-cycle-completed-gallery-'+ip+'-20261130')for ip in ['11','8']};cp['model_transport_measurements']=read('tl-cycle-Saved-Rs-physical-model-transport-size4-20261130');cp['transport_measurement_limits']='File sizes and JSON parse time only; not a native simulation performance profile or an algorithm comparison.';cp['fleet']=json.loads((T/'tl-fleet-fourth-reset-running-20261130.json').read_bytes());cp['pending']=['Wait for the same live Native jobs; never restart due to observation timeout.','Score both full3s windows and compare first trials across opposite orders using production analyze_pair.','Publish new primary data and inspect waveforms.','Independently restore Elder low-FP primary/report and completed283-observation gallery.','Remaining full-plan stages1–12 and DOCX updates remain open.'];(D/'GoalProgress-20261130-RsFourthResetControls.json').write_text(json.dumps(cp,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
p=D/'FourthImpulseResetCausalProtocol-20261130.ru.md';p.write_text(p.read_text('utf8')+'''
## Проверки и фактический запуск

На .12 и M40 прошли по8 тестов этого протокола на настоящих сохранённых
Classic/Rs моделях, без ошибок и пропусков. Проверены сохранность физики и
порога, длительность окон, различие меток, перестановка порядков,
восстановление декларации, fingerprint и отрицательные случаи.
Проверки декларации не заменяют измерения: на обеих машинах запущен
первый нативный порядок, затем запланирован обратный в той же неизменной
среде. Исход source — `78a95aff906d1099d9a02edab8f8a414a4e2a53c`.
Фактические выводы о необходимости четвёртого импульса пока отсутствуют.
[Реестр запуска](GoalProgress-20261130-RsFourthResetControls.json) содержит
Git commits управляющих файлов, manifests, тесты и состояние процессов.
''','utf8')
p=D/'ElderClassicRsSavedPairRecognition-20261130.ru.md';s=p.read_text('utf8');s=s.replace('Для всех16 фактических Test\nнаблюдений запущено построение Soma/LT-графиков через штатный renderer;\nприёмка готовых изображений ещё не выполнена.','''Для всех16 фактических Test
наблюдений завершено построение Soma/LT-графиков через штатный renderer.
Каталог отчёта — `Elder-ClassicRs-pair-Soma-LT-report-20261130.json`,
SHA256 `7d17a0553ea4f98fd921b9d32a36220017a19d020d5e75f8efcaeec729cdefbf`.
Визуальная приёмка и независимое восстановление этих графиков ещё открыты.''');p.write_text(s,'utf8')
p=D/'CurrentStatus-20261130.ru.md';s=p.read_text('utf8');pos=s.index('\n')+1;s=s[:pos]+'''
Текущий запуск: [проверка роли четвёртого входа у Classic/Rs с1FP](FourthImpulseResetCausalProtocol-20261130.ru.md),
[первичные сведения](GoalProgress-20261130-RsFourthResetControls.json).
По8 тестов прошли на .12 и M40; обе машины выполняют первый нативный
порядок. Модели и пороги фиксированы, новое обучение не запускается.
Графики всех16 Test-проб сохранённой Rs-пары и всех283 наблюдений
базовой Ns-матрицы построены. Визуальная и независимая приёмка ещё открыты.

'''+s[pos:];s=s.replace('Галерея283 проб базовой Classic\nстроится партиями256+27 согласно действующему пределу renderer.','Галерея283 проб базовой Classic\nзавершена партиями256+27 согласно действующему пределу renderer.');p.write_text(s,'utf8');print('Recorded16 server tests, two live Native controls and completed waveform galleries.')

from pathlib import Path
import os,json,datetime
D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner');T=Path(os.environ['TEMP']).resolve();now=datetime.datetime.now(datetime.timezone.utc).isoformat()
def load(p):return json.loads(p.read_bytes())
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
r12=load(T/'tl-accepted-completion-current-12-20261203.json');r8=load(T/'tl-accepted-completion-current-8-20261203.json');ns=load(D/'ClassicNsBalancedShort16Declared-20261202.json')['actual_committed_declaration_readback']
p=D/'FiniteAlgorithmLifecycleRemainder-20261203.json';d=load(p);d['UTC']=now;d['remaining'][0]['latest_readback']=r12;save(p,d)
p=D/'FiniteAlgorithmLifecycleRemainder-20261203.ru.md';s=p.read_text('utf8');s=s.replace('Последнее чтение подтверждает361\nпервичную пробу; конечный DATA4 ещё не получен.','Чтение03.12 в02:36 МСК подтверждает423\nпервичные пробы; конечный DATA4 ещё не получен.');p.write_text(s,'utf8')
p=D/'RetainedFast3TwoRecognitionDeclared-20261203.json';d=load(p);d['last_readback']=r8;d['completed_phase_readback']=load(T/'tl-Fast3-retained2-real-confirmation-readback-20261203.json');d['state']='running';d['current_scientific_verdict']=None;d['recognition_not_yet_complete']=True;save(p,d)
p=D/'RetainedFast3TwoRecognitionDeclared-20261203.ru.md';s=p.read_text('utf8');s+='''

Проверка03.12 в02:36 МСК: обе исходные матрицы с порогом100 завершены
(0 TP/0 FP/1 FN/7 TN). Для Branch реальное подтверждение выбранного
порога0,02677621381340528 дало1 TP/6 FP/0 FN/1 TN; его исходная
структура остаётся L1/1/1/1. Это подтверждение порога диагностической
модели, а не новый успешный результат обучения. Отдельный Test ещё
не выполнен. Classic продолжает подтверждение порога; конкретный
принадлежащий задаче процесс жив. По предложению порога без настоящего
подтверждения и Test конечный результат Classic не объявляется.
''';p.write_text(s,'utf8')
p=D/'AcceptedCompletionOrderProgress-20261202.json';d=load(p);d['UTC']=now;d['scientific_jobs']['Jump12'].update(last_observation=r12['UTC'],raw_trials=r12['raw_trials']);d['scientific_jobs']['Worker4'].update(last_observation=ns['UTC'],completed_cases=ns['progress']['completed_cases']);d['scientific_jobs']['Win8'].update(last_observation=r8['UTC'],completed_phases={k:{'counts':v['terminal']['counts'],'effective_threshold':v['terminal']['effective_threshold'],'terminal':v['record']}for k,v in r8['phase_results'].items()},separate_Test_complete=False);save(p,d)
p=D/'AcceptedCompletionOrderProgress-20261202.ru.md';s=p.read_text('utf8').replace('Подтверждены361 первичная проба на .12 и10 завершённых условий\nиз16 на .4;','На03.12,02:36 МСК подтверждены423 первичные пробы на .12 и13 завершённых условий\nиз16 на .4;');s=s.replace('Семь проверок декларации прошли.','Семь проверок декларации прошли. Обе исходные матрицы с высоким порогом\nмолчат. Branch завершил реальное подтверждение порога с1 TP/6 FP/1 TN;\nClassic продолжает эту фазу. Отдельные Test ещё не выполнены.');p.write_text(s,'utf8')
for p in [D/'AcceptedCompletionOrderProgress-20261202.json',D/'ScientificEvidenceCredit-20261203.json',D/'ClassicRsShort16ReaderGallery-20261203.json',D/'FiniteAlgorithmLifecycleRemainder-20261203.json',D/'RetainedFast3TwoRecognitionDeclared-20261203.json']:
 d=load(p);assert d.get('whole_plan_complete')is not True
print(json.dumps({'updated':5,'raw_trials':r12['raw_trials'],'Ns_cases':ns['progress']['completed_cases'],'recognition_Test_complete':False}))

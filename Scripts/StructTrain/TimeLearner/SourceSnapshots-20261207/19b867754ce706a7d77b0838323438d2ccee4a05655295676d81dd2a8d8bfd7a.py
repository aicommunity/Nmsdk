from pathlib import Path
import os,json,datetime
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner';T=Path(os.environ['TEMP'])
def read(n):
 x=json.loads((T/(n+'.json')).read_bytes());assert x['rc']==0;return json.loads(x['stdout'])
r=read('tl-cycle-Elder-Rs-pair-closed-final-readback-20261130');t=read('tl-cycle-Elder-Rs-pair-actual-physics-and-timing-20261130');p=D/'GoalProgress-20261130-ClosedCadence-COn-Fourth.json';c=json.loads(p.read_bytes());c['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();c['Elder_saved_Classic_Rs_pair']=dict(execution='completed',same_matrix=True,new_cold_Train_claimed=False,training_outcome_not_reclassified=True,recognition=r,actual_physics_and_timing=t,full_Test_primary_archive=dict(job='Elder-ClassicRs-pair-actual-Test-primary-20261130',state='dispatched; awaiting archive publication',original_Train_primary_closure_not_claimed=True),causal_necessity_of_fourth_pulse_not_proved=True,order_ITI_robustness_not_proved=True,all_patterns_Soma_LT_gallery_pending=True);c['latest_fleet']=json.loads((T/'tl-fleet-closed-science-continued-20261130.json').read_bytes());c['next_scientific_priority']='Saved Classic/Rs models with1FP: validate role of fourth impulse and order/ITI with frozen thresholds; distinguish replay from new cold learning. Complete current primary publication and plots without recalculating finished observations.';p.write_text(json.dumps(c,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
text='''# Два сохранённых состояния Classic/Rs: фактическое распознавание, 30.11.2026

На Elder завершены проверки двух сохранённых Classic-моделей с настройкой
сопротивления кончиков. Обе после настоящего импорта, выбора порога и его
реального подтверждения дали1 TP,1 FP,0 FN,6 TN в отдельном frozen Test.
Это результат распознавания сохранённых состояний. Новое холодное обучение
этим опытом не выполнялось; исходный статус обоих Train — `budget_exhausted`.
Сертификат Exact и независимая положительная выборка не заявляются.

| Состояние | L по входам | Rs по входам, МОм | Порог | TP/FP/FN/TN |
|---|---|---|---|---|
| `candidate-Classic-Rs` | 241,201,1,1 | 8,090169943749473;8,090169943749473;86;86 | 0,025281886382090682 | 1/1/0/6 |
| `baseline-Classic-Rs` | 238,198,1,1 | 86;86;86;86 | 0,014648689129358891 | 1/1/0/6 |

На каждом входе Ns=1. Для каждой модели выполнены полные8 наблюдений
при исходном высоком пороге100, затем8 наблюдений подтверждения выбранного
порога и8 отдельного Test с фиксированными моделью и порогом.
При пороге100 обе молчали:0 TP/0 FP/1 FN/7 TN; это не успешное распознавание.
Подтверждение и Test каждой модели совпали по счётчикам1/1/0/6.
Порог выбран на той же восьмёрке: протокол Historical Same-Matrix.
Две детерминированные проверки не считаются независимыми случайными повторами.

Целевые входы зарегистрированы в моменты0,01;0,09;0,25;0,49с.
У первого состояния целевой спайк зарегистрирован в0,493с, у второго —
в0,4935с: соответственно на3 и3,5мс позже последнего импульса.
В этих двух пробах нет выявленного у некоторых Ns-моделей досрочного
целевого ответа. Однако положительная задержка сама по себе не доказывает,
что четвёртый импульс необходим для срабатывания: это требует отдельного
изменения входа при фиксированных модели, пороге и предыстории.

Совпадение конечных счётчиков не доказывает эквивалентность алгоритмов
или сигналов: геометрия, сопротивления, пороги и hashes моделей различаются.
Результат удовлетворяет пользовательскому критерию включения в описание
работающих семейств TP≥1/TN≥2. Он не означает завершения этапа обучения
или устойчивости к произвольному порядку предъявлений и интервалам.

## Источники и оставшиеся проверки

[Компактный реестр](GoalProgress-20261130-ClosedCadence-COn-Fourth.json),
раздел `Elder_saved_Classic_Rs_pair`, содержит полные model revisions,
Native execution records, параметры, первичные времена входов/спайков и
проверку временных характеристик штатным scorer. Итоговый файл выполнения:

`/home/user/timelearner-refactor/readbacks/Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r4/result.json`

SHA256: `9b3479643c3e1dedf1a3325a10456b28691070be43d1aa5552f178baf4c983d6`.

Первичные пробы находятся на disk2tb:
`/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r4`.
Это действующее место первичных данных, а не уже подтверждённый каталог
канонического архива. Подготовлена отдельная публикация
`Elder-ClassicRs-pair-actual-Test-primary-20261130`; её завершение и
независимое восстановление ещё проверяются. Полнота архивной истории
исходных Train не выводится из успешного нового Test.

Далее нужны временные графики Soma/LT со всеми входами для всех8 паттернов,
визуальная приёмка, проверка роли четвёртого импульса, порядка и интервалов.
Эти проверки имеют приоритет перед расширением отрицательных Ns-серий
без нового научного вопроса. Исторический replay, новый cold Train и
robustness остаются разными уровнями доказательности.
'''
(D/'ElderClassicRsSavedPairRecognition-20261130.ru.md').write_text(text,'utf8')
p=D/'CurrentStatus-20261130.ru.md';s=p.read_text('utf8');pos=s.index('\n')+1;s=s[:pos]+'''
Новый завершённый результат: [два сохранённых Classic/Rs состояния на Elder](ElderClassicRsSavedPairRecognition-20261130.ru.md)
дали1 TP/1 FP/0 FN/6 TN в реальном подтверждении порога и отдельном Test.
Целевые спайки следуют за последним импульсом на3 и3,5мс. Это проверка
сохранённых моделей, без нового cold Train и без доказанной robustness.
Архивация полной новой Test-серии, её графики и причинные проверки открыты.

'''+s[pos:];p.write_text(s,'utf8')
p=D/'README.md';p.write_text('''Поздний срез30.11: [Elder, два сохранённых Classic/Rs с1FP и6TN](ElderClassicRsSavedPairRecognition-20261130.ru.md).
Оба подтвердили исходный target после последнего импульса; независимая
проверка порядка/интервалов, графики и архивная приёмка ещё открыты.

'''+p.read_text('utf8'),'utf8');print('Recorded completed saved-model Rs recognition; no new-Train claim.')

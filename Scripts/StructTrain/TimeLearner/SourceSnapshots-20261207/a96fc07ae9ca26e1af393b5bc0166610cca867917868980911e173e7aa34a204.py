from pathlib import Path
import subprocess

P=Path('C:/Users/Bakhshiev/.codex/worktrees/tl-final-docs/pulselib')
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')

def edit(p,old,new):
    raw=p.read_bytes();s=raw.decode('utf-8');newline='\r\n' if b'\r\n'in raw else '\n'
    old=old.replace('\r\n','\n');s=s.replace('\r\n','\n')
    assert s.count(old)==1,(p,'expected unique old text')
    p.write_bytes(s.replace(old,new).replace('\n',newline).encode('utf-8'))

for name in ('NNeuronTimeLearner.md','NNeuronTimeLearnerBranch.md'):
    edit(P/'Docs/Components'/name,
'''**Кандидат исправления Delay24.11.2026:** новое значение применяется до
штатной записи свойства Rdk; сохраняются AutoScale и прежняя граница1,55с.
Native-владение и источник связанного дочернего свойства не обходятся.
Исполнение исправленного кода ещё ожидает серверной проверки.
[Контракт и область18 проверок](../Analysis/TimeLearnerDelayOwnership.ru.md).''',
'''**Проверка Delay завершена24.11.2026:** все18 адресных случаев обеих
топологий прошли, включая связанные свойства и native-владение. Новый
аргумент применяется до штатной записи свойства Rdk; AutoScale и прежняя
граница1,55с сохранены. Первоначальный набор132 имел130 pass и две ошибки
подготовки связи; он не переименовывается в132/132.
[Контракт](../Analysis/TimeLearnerDelayOwnership.ru.md) и
[первичные результаты/ограничения](../../../../Docs/StructTrain/TimeLearner/DelayConnectedFixture-20261124.ru.md).

**Актуальность06.12.2026:** алгоритмические и lifecycle-контракты
[A1–A8/L1–L8/H1 приняты](../../../../Docs/StructTrain/TimeLearner/AlgorithmLifecycleAccepted-20261203.ru.md),
дополнительно приняты исправления legacy bool и проверки scalar Build.
Полноту исходного плана определяет
[поэлементная ведомость](../../../../Docs/StructTrain/TimeLearner/FinalPlanRequirementLedger-20261206.ru.md),
а не исторические статусы ниже. Число импульсов в научном описании —M;
старые имена API и конфигураций сохраняются.''')

edit(P/'Docs/Analysis/TimeLearnerDelayOwnership.ru.md',
'''# Пауза DatasetMatrix: кандидат свойства и владелец

24.11.2026. Общий контракт для `NNeuronTimeLearner` и
`NNeuronTimeLearnerBranch`. Изменение находится в отдельной ветке;
проверка исправленного кода на реальных компонентах ещё не завершена.''',
'''# Пауза DatasetMatrix: значение свойства и владелец

Общий контракт для `NNeuronTimeLearner` и `NNeuronTimeLearnerBranch`.
Адресная приёмка24.11.2026 завершена:18/18 реальных проверок прошли на
исправленном fixture. Текущее уточнение06.12.2026 меняет только описание
статуса, не setter, физику или область подтверждённых режимов.''')
edit(P/'Docs/Analysis/TimeLearnerDelayOwnership.ru.md',
'''Исполнение этих18 случаев до/после, активная Running-проба, смена
частоты/размерности и общая lifecycle/storage-матрица ещё требуют
серверной приёмки. Компиляция или наличие тестов не означают её завершения.
[Корневой baseline и квитанции](../../../../Docs/StructTrain/TimeLearner/DelayOwnershipBaseline-20261123.ru.md).''',
'''Все18 исправленных случаев действительно выполнены без пропусков.
Исходный полный набор132 дал130 pass и две ошибки fixture: общий
`AttachTo` не создавал проверяемую связь. После перехода fixture на
штатный `SetPointer` оба сценария проверяют также смену самого источника.
Алгоритм setter ради теста не менялся. Исходный отрицательный JUnit
сохранён и не объявляется132/132.
[Точные SDK, JUnit, закрытие процессов и независимый архивный readback](../../../../Docs/StructTrain/TimeLearner/DelayConnectedFixture-20261124.ru.md).

Эти18 проверок не доказывают любую комбинацию Running/частоты/размерности.
Общая конечная lifecycle-приёмка имеет отдельные
[A/L контракты](../../../../Docs/StructTrain/TimeLearner/ReviewedContractCoverage-20261202.ru.md)
и [семантическую сверку параметров](../../../../Docs/StructTrain/TimeLearner/PropertyRequirementEvidenceAccepted-20261205.ru.md).
Отсутствующее измерение не достраивается из наличия кода или компиляции.''')
edit(P/'Docs/Components/TimeLearnerSharedLifecycle.ru.md',
'''Кандидат механического выделения из Pulse `cc97149c90ce98ff24ca688452f4a40d54e0e63d`; runtime-приёмка ещё требуется.''',
'''Механическое выделение из Pulse `cc97149c90ce98ff24ca688452f4a40d54e0e63d`
имеет [реальную приёмку18/133 и сравнение700 CSV](../../../../Docs/StructTrain/TimeLearner/SharedLifecycleNormalAcceptance.ru.md).
Это ограниченный A/B конкретного inventory, а не утверждение равенства
всех протоколов. К06.12.2026 также приняты
[конечные A/L контракты](../../../../Docs/StructTrain/TimeLearner/AlgorithmLifecycleAccepted-20261203.ru.md)
и [legacy-диагностика bool](../../../../Docs/StructTrain/TimeLearner/LegacyLifecycleBoolAccepted-20261205.ru.md).
Первоначальная постановка проверок ниже сохранена как описание своего снимка.''')
edit(P/'Docs/Components/TimeLearnerSharedLifecycle.ru.md',
'''До merge требуются реальные scheduler/native gates, canaries пропуска нестабильной сомы в обеих топологиях, interruption/reset/default и A/B наблюдения с исходным SDK.''',
'''На момент постановки требовались реальные scheduler/native gates, canaries пропуска нестабильной сомы, interruption/reset/default и A/B с исходным SDK; фактические результаты перечислены в ссылках выше.''')

intro='''> **Текущая сверка06.12.2026:** [поэлементная ведомость89 требований](FinalPlanRequirementLedger-20261206.ru.md)
> зачитывает86 по принятым доказательствам. Открыты сквозная актуализация
> канонических документов, согласование текущих указателей и конечная
> интеграция/проверка closure. Это не объявление завершения всего плана.
> [Научная матрица](FinalScientificMatrixCredit-20261205.ru.md),
> [реестр свойств](Stage01Accepted-20261205.ru.md),
> [миграция](Stage09Accepted-20261205.ru.md) и
> [финальные DOCX](AlgorithmReportsV7Accepted-20261205.ru.md) уже имеют
> отдельную приёмку. Новых научных расчётов эта сверка не создаёт.
>
> Ниже — накопительные датированные записи. Старые «ещё не реализовано»,
> «выполняется» и таблицы частичной готовности относятся к своим снимкам;
> они не заменяют текущую ведомость. Исторические результаты сохранены.

'''
for n in ('ImplementationStatus.ru.md','ExperimentReadiness.ru.md','PlanCompletionAudit-2026-10-25.ru.md','PlanCompletionAudit-2026-10-27.ru.md','PlanCompletionAudit-2026-11-01.ru.md','PlanCompletionAudit-2026-11-04.ru.md'):
    p=R/'Docs/StructTrain/TimeLearner'/n
    b=p.read_bytes();assert b'FinalPlanRequirementLedger-20261206'not in b
    nl='\r\n'if b'\r\n'in b else'\n'
    p.write_bytes(intro.replace('\n',nl).encode('utf-8')+b)

print('Updated4 Pulse docs and6 Root operational/history pointers; numerical code unchanged.')

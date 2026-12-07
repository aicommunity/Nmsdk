from pathlib import Path
import ast,subprocess
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
for name in ['Scripts/StructTrain/TimeLearner/capacitance_training.py','Scripts/StructTrain/TimeLearner/tests/test_capacitance_training.py']:ast.parse((R/name).read_text('utf8'))
p=R/'Docs/StructTrain/TimeLearner/CapacitanceModeAdmission-20261130.ru.md';p.write_text('''# Допуск поиска с поправкой ёмкости,30.11.2026

Модуль `Scripts.StructTrain.TimeLearner.capacitance_training` готовит явный
фактор C-Off/C-On для существующего задания Native API. Он сохраняет модель,
топологию, интервалы паттерна, амплитудные цели, допуски, ограничения поиска,
режим Calculate и терминальный протокол. C-Off меняет только идентификатор
нового запуска. C-On выбирает существующий формат конфигурации4 внутри
сохранённой оболочки6–9, включает запись физического C0 и объявляет поиск.

Параметр `maximum_relative_change` задаёт предел поправки к исходному значению
каждого канала. Исходные C0 определяются реальными дочерними компонентами
и образами storage при нативной подготовке. Декларатор не создаёт значения
C0, не присваивает общий parent C и не меняет образы работающих экземпляров.
Равенство новых исходных графов прежнему C-Off ещё проверяется нативным
preflight; декодирование JSON не является таким доказательством.

Для первого научного допуска предполагается явная политика масштабов
0,75–1,25 относительно C0, subdivision_depth=0, максимум4 контекста,
256 сегментов в регионе и8192 элемента курсора. Это отдельный заявленный
режим; C-trim остаётся выключенным в исходном сравнении. Заданные допуски
1e-5 и0,02с не расширяются. Модельные и вычислительные ограничения
сохраняются; фактически исполненные C-контексты должны быть перечислены
в результатах, включая исходы без применения фактора.

Существующая конфигурация с C-history не принимается за новый C-Off baseline:
повторное обучение не должно незаметно переопределять C0. Неизвестные поля,
неактивный диапазон, поправка за пределами политики и число контекстов выше
лимита кандидатов отвергаются до запуска. Унаследованное свойство
`optional_modes.sync_capacitance_trim` остаётся0: оно не подменяет новый
явный `capacitance_search`, и его неподдерживаемый режим1 не объявляется
проверенным фактором эксперимента.

Статус этого commit: реализована подготовка декларации и адресные тесты
неизменности остальных условий и отрицательных случаев. Проверки выполняются
на серверах; их результаты и настоящий Native preflight/Train ещё ожидаются.
Допуска всех физических профилей, сходимости или признания этапов7/8 нет.
''','utf8')
paths=['Scripts/StructTrain/TimeLearner/capacitance_training.py','Scripts/StructTrain/TimeLearner/tests/test_capacitance_training.py','Docs/StructTrain/TimeLearner/CapacitanceModeAdmission-20261130.ru.md']
def git(*a):return subprocess.check_output(['git','-C',str(R),'-c','diff.ignoreSubmodules=all',*a],text=True,encoding='utf8',stderr=subprocess.STDOUT,timeout=120).strip()
assert not git('diff','--cached','--name-only');git('diff','--check','--',*paths);git('add','--',*paths);assert set(git('diff','--cached','--name-only').splitlines())==set(paths);print(git('commit','-m','Declare measured capacitance search while preserving cold model and budgets'));print('HEAD',git('rev-parse','HEAD'));print(git('push','origin','HEAD:refs/heads/codex/timelearner-science-followup-20261128'))

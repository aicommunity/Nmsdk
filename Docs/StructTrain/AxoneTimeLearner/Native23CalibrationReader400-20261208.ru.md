# Объединённое чтение восьми Cal-кейсов Native23

Подготовка8.12.2026. native23_calibration_reading.py объединяет source-qualified
390/392/393 с независимой декларацией инженерной пачки frozen9475/7e24:
M2/2кГц/end600/full4 somas, target[.01,.08]/ticks20,180 и common foil
[.01,.1]/ticks20,220, начальныйThreshold1у.е., bounds1e-9..1у.е.
Это отдельный reader400, не400 выполненных научных Cal-панелей.

Пять scale-кейсов1/2/4/8/16 требуют summary и точное множество всех
Characterization/Candidate/Confirmation файлов; пересчитываются все schema3
frames/native histories, общие окна, журналSHA, primary projection, proposal
и решения. Отрицательные NoMeasuredGap и провалы confirmation сохраняются.
Для actual threshold edits проверяются полные physical receiver images:
canonical hashes, связь с observation model hashes, typed binary64 threshold
и равенство всей остальной физической модели. У inactive peers должны
сохраняться прежние model hashes. Whole tree images в этом fixture не записаны;
physical ownership отдельно не аттестуется этим reader.

MissingReset/OmittingRecipient — guard-only: файлов нет, эти случаи никогда
не считаются калибровкой. StoredObservationMutation содержит два оригинальных
Characterization окна без finished summary. Читаются именно они; изменённая
load-copy не сохранена, отрицательный guard подтверждает отдельный C++ JUnit.
Ни пустые guard cases, ни mutation case не выдают Cal accepted.

12 новых source checks используют рукописные601-frame matrices и аналитическую
golden evidence393 как builder; старые390/392/393 suites не повторяются.
Проверяются1/2/16 negative full-series, static declaration, guard/mutation
scope, пропуски/лишние файлы/неправильные roster/пачки/метки/начальный profile,
внутренняя frame mutation, threshold-only edit, подмена другой физики,
неверные typed metadata/observed hashes и inactive peers.
Проверки только на .15, OwnedWorker512MiB/16/600с; до результата — source only.

Весь Native23 reader ещё должен связать эти8 с12 pure-projection и3 own-feedback
cases, lifecycle399, capture/JUnit369, actual physical profiles, joint traces,
полным sealed archive и quantity. Этот компонент не запускает модель и
не разрешает Native5/full scientificP8.

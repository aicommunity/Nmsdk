# Контекст доказательств распознавания внутри задания

Часть реализации [плана R0–R4](NeuroModelerRecordingReductionPlan-20261206.ru.md).
Статус: реализация и контрактные проверки подготовлены; новая проверка ещё не
выполнена. Это не приёмка R1–R4 и не объявление поддержки переносимых входных
доказательств runtime.

`SessionRecognitionProofs` явно принадлежит заданию и реализует раздельные
интерфейсы output store и read-only resolver. Созданные им адаптеры сохраняют
фактические samples через существующий writer. После закрытия наблюдения контекст
вычисляет raw content ID, сохраняет числовые метаданные отдельным tiled snapshot
и помещает ссылки в дисковый индекс. Повторный запрос того же доказательства не
создаёт копию trace или snapshot. Другое размещение при совпавшем content ID
отвергается: вспомогательные LT-записи нельзя потерять при устранении повторов.

Проверяемая принадлежность output session хранится только в памяти как weak
identity. Она не сериализуется и не входит в физическую identity. Входное binding
не имеет callbacks записи или этого признака владения. Оно открывает записанное
наблюдение, проверяя исходный terminal packet. Raw context восстанавливает
бинарные представления чисел; вызывающий codec затем обязан проверить неизменность
семантических метаданных, прежнюю scientific validity и content ID.

LT observer сообщает каждый закрытый сегмент с отдельными ссылками на values и
availability, статусом, числом samples и числовой identity физического наблюдения.
Смена источника закрывает сегмент с причиной `lt_source_changed`; последующие
capture points сохраняются в следующем сегменте. Метаданные сегментов пишутся на
диск, а не накапливаются в векторе процесса. Метаданные одного объекта ограничены
1 МиБ; число объектов не увеличивает размер словаря в памяти.

Перед `NativeJobRecording::Close` вызывающий код обязан один раз выполнить
`FinishIndex`. Индекс формируется через временный файл, SHA и потоковую запись
логического member `recording-objects/index.jsonl`. Владелец сессии не хранит
контекст, поэтому цикла owner/context нет.

Следующий шаг — подключение контекста к Calibration/Transport и упаковка
проверяемых внешних capsules с полным набором LT-сегментов. Текущая реализация
разрешает только собственные данные задания, не ищет предыдущие контейнеры
по каталогам и не объявляет новые runtime capabilities. Legacy default сохранён.

Подготовлены контракты `SessionProofs`, `RawContextSnapshots` и расширенный
`LTReadouts` в `recording_recognition_reader`: read-only binding, raw signed zero,
повторная ссылка, отсутствующий объект, запрет считать import output-сессией,
однократная публикация индекса и границы LT-сегментов. Факт прохождения должен
быть записан отдельной квитанцией с точными source SHA, testsRun и skipped.

## Явный контекст закрытого источника

`RecordedRecognitionProofInput` получает абсолютный путь одного контейнера,
его ожидаемые размер/SHA, описание index member и дисковый бюджет scratch.
`ArtifactContainer` проверяет полный контейнер и формирует дисковый список
checksum кадров. Каждый прочитанный кадр samples, raw context и LT-наблюдений
дополнительно сверяется с этим списком. Заново подписанный изменённый кадр не
становится допустимым под прежним source context.

Индекс читается построчно с пределом 1 МиБ на запись. Дубликаты объектов и
LT-сегментов отвергаются. Resolver проверяет физическую привязку каждого
LT-сегмента, его identity, revision, sample count и явный статус закрытия.
Чтение не создаёт callbacks записи и не вызывает Calculate. Сам контейнер не
копируется: это явная зависимость от проверенного источника, размещение и
доступность которого должен обеспечить внешний resolver задания.

На данном срезе класс ещё не подключён к декодеру внешнего transport context.
Runtime capability и defaults сохранены. Новые проверки источника подготовлены,
но до отдельной квитанции считаются невыполненными.

## Проверенный срез

Windows-контракты на Root `50bed8060e68…`, Rdk `3b5c60737e8d…`, PulseLib
`adb701f33e33…` прошли 12/12 без пропусков. Проверены собственное и read-only
внешнее binding, raw context через несколько chunks, LT-сегменты, SHA источника,
лимит индекса и запрет подмены кадра повторно подписанным. Процессы всех стадий
закрыты. См. [квитанцию](RecordingSessionProofValidation-20261210-v1.json).
Это не проверка физического расчёта или подключения job source context.

Сериализатор наблюдений вынесен без изменения тел функций в production-файл
`NativeRecognitionTrialCodec.cpp`. Контракт линкует этот codec напрямую,
физический executor остаётся в `NativeRecognitionTrial.cpp`. Полная библиотека
подключает оба файла через свой штатный список исходников.

## Передача контекста через задание

Добавляется внешняя оболочка `timelearner_recorded_source_job/schema1` с полями
`job`, `recording_sources` и подписью всей оболочки. Внутренний подписанный job
или `timelearner_recorded_job` остаётся неизменным. Каждый источник задаёт
проверяемый container record, index member, его дисковый бюджет и явный список
content IDs. Чтение оболочки требует явного opt-in вызывающего декодера.
Необъявленная поддержка, повторное использование контекста и вложенные оболочки
отвергаются. Runtime capability пока не опубликована; подключение исполнителей
ещё впереди.

`RecordingProofContext` формирует маршруты IDs на диске и проверяет источники до
импорта модели. Неоднозначные маршруты, включая совпавшие input/output IDs,
отвергаются. Новый runner должен задавать уникальную identity попытки/запросов,
чтобы повтор расчёта не создавал неоднозначную привязку вспомогательной записи.
Read-only binding и каждый открытый reader удерживают scratch-контекст до конца
чтения. Контракты оболочки, маршрутизации и этого жизненного цикла подготовлены;
новый срез ещё не проверен.

Python: `ProofSource` принимает явные container/index records и лимит индекса.
Общий `load_recorded_observation`/`decode_recorded_observation` требует передать
его и независимо объявленную длительность запроса для `samples_ref/schema2`.
Raw context восстанавливает знаковый ноль; raw content ID совпадает с C++.
На срезах `78af524681…` и `bfb0df2f91…` прошли 116 Python-проверок без пропусков;
C++ → Python проверка находится в [квитанции v2](RecordingSessionProofValidation-20261210-v2.json).
Это проверки codec/resolver, не приёмка физического расчёта.

## Подключение исполнителей

На проверенном срезе `6abbaca0dd…` прошли 12 C++-контрактов и C++ → Python
roundtrip: оболочка job, отказ без capability opt-in, маршрутизация, отказ при
неоднозначности, reader со сроком жизни scratch и отсутствие цикла владения.
См. [квитанцию v3](RecordingSessionProofValidation-20261210-v3.json).

В следующем срезе Calibration/PostTune получают общий resolver и собственный
output store только при явной binary recording policy. Матрицы используют
проверяемые ссылки, index закрывается до контейнера. Evaluate передаёт read-only
resolver при импорте frozen recognition state. Внутренние jobs и legacy default
не изменены. `recording-input.json` сохраняет подпись входной оболочки и исходные
пути как provenance; перенос зависимостей в архив ещё требует подключения
collector/publisher. Native acceptance этого среза ещё не выполнена.

## Встроенный PostTune обучения

Train с явной двоичной политикой передаёт собственный proof store и resolver во встроенную finalization, сохраняет индекс перед закрытием контейнера. Output capability привязывается после проверки исходного графа и до первого расчёта. Legacy и preflight сохраняют прежний путь. Компиляция и физическая приёмка этого подключения ещё требуются. Python-прогон p4: 120/120 без пропусков; см. RecordingPythonProofValidation-20261210-v3.json.

## Чтение calibration matrices

Добавлен явный Python-декодер native_calibration_matrix/schema2 с проверенным proof_source и независимыми duration из requests. Он возвращает ленивые строки общего observation API; существующие научные проверки и semantic SHA работают по восстановленным данным. audit_calibrated_state принимает schema2 при совпадении схем proof и matrices. Проверки новых изменений ещё предстоят; полноценная приёмка native calibrated package/schema2 остаётся обязательной. MSVC s1: 14/14 compile-only единиц исходной версии 14af35b9, не физический прогон и не проверка последующего Train подключения.

Python ProofContext добавляет маршрутизацию только объявленных content IDs к явно перечисленным проверенным контейнерам. Маршруты хранятся на диске; неизвестные, отсутствующие и повторяющиеся IDs отвергаются. Контекст закрывает свои readers и должен оставаться открытым до завершения потребления ленивых observations. Новые проверки маршрутизации ещё не выполнены.

Подтверждённые последующие прогоны: p5 — 123/123 Python без пропусков (Root 93e4e08f); s2 — 14/14 compile-only единиц, включая Train proof store (Root 4a8b0929). Все owned processes закрыты. Эти прогоны не проверяют более поздний Python ProofContext и передачу resolver в PulseLib finalization-entry; для них нужны новые прогоны. Финальная физическая, архивная и performance приёмка остаётся открытой.

Подтверждена маршрутизация ProofContext: p6 Windows — 125/125, f2 Worker4 Linux — 125/125, без ошибок и пропусков. Linux: действующий Main registry, 1 CPU affinity, nice 10, RAM 1 ГиБ, disk 256 МиБ, floor 16 ГиБ; quota не заявляется. Cgroup закрыт, lease освобождён. Полная Windows SDK a7 подготовлена из Root 0191ae24 / Pulse d53f28e, отдельное дерево; сборка и native tests ещё не завершены.

Подготовлены Python auditors transaction/schema2 и PostTune/schema4 с явным proof_source, неизменённой проверкой исходного SHA и точной проверкой матричного представления, включая пустые и незавершённые матрицы. В расчёте PostTune maxima убран полный промежуточный список значений: один проход сохраняет первый равный максимум. Проверки этих последних изменений, особенно положительные actual compact native reports, ещё требуются.

Calibration worker подключает ProofSource из явно объявленных container/index artifact records в пределах audit execution. Индекс учитывается как вспомогательный logical member; его bytes/SHA проверяются общим audit, а содержимое — ProofSource. Положительные worker/native compact reports ещё должны быть проверены на новой SDK.

Добавлен общий job_proof_source scope для явно объявленного индекса в signed execution inventory; Calibration и live Train используют его при аудите PostTune. Pure recognition APIs принимают явный proof_source для calibrated schema2. Подключение plot/report entry points и portable archive dependencies остаётся незавершённым. Последний завершённый Python-прогон p7: 131/131; более поздние изменения scope/API ещё не проверены.

Последующие проверки: p7 131/131 и p8 132/132 Windows без ошибок/пропусков, owned groups закрыты. Частный Linux SDK f1 распакован из 18 SHA-checked Debian packages; GNU f3 не прошёл configure из-за отсутствующей multiarch qmake link (нужен qt5-qmake отдельно от qt5-qmake-bin). Прогон сохранён как failed, C++ тесты в нём не запускались. Следующая распаковка f2 в новом каталоге включает 21 пакет; системной установки нет.

Исправлена изоляция IO в SessionRecognitionProofs::onObservation: Check больше не выбрасывает ошибку в physical executor из callback. Close/Register выполняются внутри recording boundary, ошибка остаётся latched для внешнего job Check. Добавлена C++ fixture plain/content proof callbacks после принудительной invalidation с проверкой unchanged physical fields и controlled outer failure; выполнение ещё требуется. Эта правка отсутствует в уже запущенной полной SDK-a7 (Root 0191ae24/Rdk57678a8d), поэтому её результаты нельзя объявлять финальной приёмкой последнего исходного дерева.

W9 завершён на Root b4ea8eff80 / Rdk fa961a3f: 12/12 C++ и один C++→Python roundtrip, без пропусков, все owned processes закрыты. Новая IO callback fixture проверяет plain/content sinks и latch ошибки для внешнего job. См. RecordingSessionProofValidation-20261210-v4.json. Полная физическая проверка последнего closure ещё не выполнена.

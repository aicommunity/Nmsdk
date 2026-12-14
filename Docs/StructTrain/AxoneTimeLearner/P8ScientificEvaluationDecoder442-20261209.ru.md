# Типизированный decoder научной оценки P8

После принятых440/441 добавляется чистый переводчик JSON-request в
AxoneArborEvaluationConfig. Он нужен настоящему scientific case runner
для независимых Test/HistoricalReadout/ColdTargetReplay по всем400 входным
панелям. Панели не являются полной матрицей экспериментов: физические
профили, Train/расписание/shared-search/рост и бюджеты задаются отдельно.

DecodeAxoneArborEvaluation не создаёт модель, не читает файлы, не собирает
fingerprints с текущей сети, не вызывает Reset/Calculate и не меняет пороги.
Строгая закрытая схема проверяет все13 корневых полей, типы вложенных
объектов и массивов, границы количества получателей/полных пачек/тактов,
конечные числа, целые лимиты и назначенные способы записи.
Далее вызывается принятый ProjectAxoneArborEvaluation: он сохраняет
Cal/Test separation, primary own-target projection, полную запись всех
получателей и отдельный cold window после каждого нового импорта.

Fingerprint из JSON сам по себе не подтверждает настоящий экспорт/Cal.
Научный runner обязан сверить admitted config с точными panel/corpus Git
байтами и реальными архивами до конструирования физического компонента.
Неполные/диагностические исходы не становятся Confirmed. Decoder не
выдаёт runtime admission и не проверяет физику на основании строки SHA.

Добавлены6 новых чистых C++ checks в отдельной translation unit.
Синтетические M4/20кГц пачки проверяют типизацию и double/tick сохранность,
не заменяют исторические паттерны и не считаются физическими опытами.
Проверяются неизвестные/отсутствующие поля, неверный порог/Cal state,
неизвестная фаза/несколько cold окон, переименованный Cal-пакет,
отсутствующий durable sink и дробный лимит.

Компиляция и исполнение442 ещё не выполнены. Их следует делать на .15
в новой namespace, компилируя только два новых TU: decoder и его tests.
Принятые43802/394 объекты и старые27/Store5/Native23 не пересобирать и
не повторять ради этой проверки. Затем требуется Python/native request
bridge для реальных400 деклараций, полные scientific case configs,
научный Train/Cal/Test executor и независимый научный reader.
Расписания и сценарии полногоP8, всеP7/интеграция/чистый повтор/отчёт
сохраняются. Допустимые safe-step границы текущего interleaved координатора
явно описаны в ArborInterleavingAdmissionDesign-20261205.ru.md (уточнение6.12);
историческая фраза Plan о single-window не означает приёмки другого scheduler.

## Первое получение машинного кода

Подготовлен отдельный controller compile-evaluation-decoder442.py:
два новыхTU,все92 настоящих объектов438 переносятся без компиляции,
добавляются decoder.obj и decoder-tests.obj;линкуются94 объекта.
Все640 прежних source records438 обязаны совпасть,новых ровно3.
Материализуются все исходники/заголовки полного declared scope,а фактические
MSVC header dependencies сверяются с Git и замороженнымSDK/внешними roots.
Прежние394 helpers и11-test compiler lifecycle qualification неизменны.

Толькоcompiler/link/list6,без test bodies/моделей,в новом OwnJob
6ГиБ/16proc/7200с;собственныеcompiler auxiliaries ждут естественного
закрытия≤1800с. Каждый успешно созданныйobj иEXE сохраняется немедленно;
ошибка последующего оформления не разрешает его пересборку.
Источник/конфиг уже вGit;AST/upload/actual запуск ещё требуются.

## Закрытая первая сборка

9.12.2026 UTC: controller297733cd/Pulsee9d93b80/Binca7760f0,
descriptor5366B/SHA8a97f3e565b18df30996ad81aa4acf4e640f8e06fb89b36267e402fd5a7973b5.
Перед отправкой7 полных scopes проверены изолированно;4 Python AST на .15.
TaskAX442-First-Evaluation-Decoder-Codegen-n15-01 зарегистрирован один раз.

Worker14008/creation134412998566885432/exit134413008555929681:
natural0/valid/allclosed/noforce998.9143448с. Толькоdecoder иновый
отдельныйtestTU скомпилированы0/0;линковка0,список6 подтверждён.
Все92 прежнихобъектов438 сохранены;всего94 link inputs.
Реальные643 materialized Git blobs,включая640 прежнихи3 новых,
а также consumed headers повторно сверены. Тела6 тестов ещё не исполнялись.

Proof4064B/SHA256
23a0a76894615f1f460e09b340e3030e68efaa85cb5f173bb845eac352679ea5.
44raw494256B+manifest17412B/SHA256
103abbf2a1fdfc4737ad9e1750e3de21fd3f968bb90223e66d581b42d77bb73d
сохранены в Attempts/closed-evaluation-decoder442-evidence-01 корня/Bin.
Новыйobj/EXE не пересобирать ради оформления. Далее runtime artifact
admission ипервыйNative6;научнаяфизика400 этимне выполнена.

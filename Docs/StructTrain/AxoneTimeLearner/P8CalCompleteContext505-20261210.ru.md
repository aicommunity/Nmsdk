# Полный контекст Python перед первым Native Cal

503 и504 остановились в подготовке до case-worker, capacity reserve и Native.
503 имел неверное package name для model_identity;504 не загрузил новые
reader dependencies, которых нет в sparse frozen SDK. Это ошибки подключения
служебного Python-кода. Сохранённые original результаты complete=false не
объявляются научным отрицательным Cal; обучение и расчёты модели не повторялись.

505 явно загружает квалифицированные499 model_identity (в полном package
namespace), framed_artifacts, joint_calibration_observation,
durable_arbor_store_reading и p8_scientific_artifact_reading. Каждый файл
проверяется против его опубликованного Git blob. Frozen SDK не патчится,
используется отдельный контекст текущего Python worker. Новый C++ или link
не требуется: принятый501/502 runtime5636c1f4… не меняется.

Вся подготовка вынесена в отдельный Job2ГиБ/16/1800с до резервирования и Native:
оба старых Task Scheduler должны быть Ready/exit1, SQL allocations обоих=0,
их case-worker и primary directories отсутствовать. Проверяются real runtime
и его protected records, original495 seal/Train499 proof/rest537247байт,
декодируется original report, вычисляется постоянный физический Cal key и
проверяется отсутствие уже занятого claim. Подготовка сохраняет собственный
proof с явными models_executed/Native_started/reservations_created=false.
Только после natural0/allclosed этого Job возможен отдельный case-worker,
который ещё раз проверяет границы и получает новый ресурсный ticket/claim.

Физическая постановка, inputs, исходный Train, C++ Cal-only entry и лимиты
Cal не изменены относительно503/504; Test в них отсутствует. Протокол
P8-retained505-Cal-only-v1.json сохраняет точные references и runtime FP.
Source505 ещё не проверен серверной AST и не исполнялся. P8 остаётся первым,
P7 отложен; весь Cal/export/Test и общая цель ещё не приняты.

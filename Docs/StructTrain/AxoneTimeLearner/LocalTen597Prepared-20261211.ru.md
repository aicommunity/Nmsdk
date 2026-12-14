# Десять локальных условий: подготовка597 завершена

На .15 завершён подготовительный worker9680, FILETIME134414658266216553→
134414658856393201, Job Local\AxoneWorker-a577aff9-e78e-4557-81f2-fd8a912f60ac.
Код0, естественное завершение, all_processes_closed=true,
descendants_terminated=false. Producer rootb94ddf8f81b792d9939ba306e2124bd9d46246df,
Bin12a7000947b412f701470b9e4e724ada6ee048ad.

Проверены все десять предписанных hetero-условий, исходные565конфиги,
общие binary64 входы и runtime c1. Выданы десять tickets по8ГиБ атомарным
reserve_many в отдельном pool p8-local-ten596-capacity-v1. Старый96ГиБ
pool и его capability сохранены. Физические first claims отсутствуют;
Native, Train, Cal и Test этой партии не выполнялись.

Точные actual-runtime-конфиги,10файлов/400007байт, опубликованы в
Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/actual-TrainCal-inputs-v1,
суффикс -596.json сохраняет изначальные имена attempt новой партии.
Ветка597 исправляет только ссылку на исходный numerical586 receipt,
а не переименовывает научные условия. Полные SHA256 каждого конфига и
каждого допуска находятся в Attempts/p8-local-ten597-admission-01.
Там же verification.json3475B,
SHA256863705b887bfe21f290de9fc0bdb49462bba1d33ae70ed6b3ec11a841edbab30,
owner.json810B,
SHA256cfd3ccb7a32a79aa55d773dba67efe30a55508e1b9f70c156e4749881f7b4c32,
и supplemental-budget-authority.json1484B,
SHA2564c6eca93d16f2aaaa6e3c4f81d3459be6462cf529b7cdb37b506351b2243e2b8.
Серверный комплект: .15E/Reviews/p8-local-ten597-export-01.

Сохранены два закрытых отказа до Native и резервов:595 — недостаточная
quantity прежнего pool;596 — ошибочно изменённый фрагмент checksum586
при смене номера исходного скрипта. В597 восстановлена исходная checksum,
проверки565 и всех десяти candidates повторены, допуски сформированы.
Прошлые исходники не переписывались; научных повторов не было.

Следующий обязательный шаг — production dispatcher: четыре задачи на .15,
шесть на .8, общий Job12ГиБ/64 на каждом узле, отдельные детские Job,
последовательный spawn и параллельный poll, общий RAM/disk watchdog,
раздельные first claims и output directories. Tickets и конфиги сами по
себе не дают права обходить эту проверку. После закрытия — консолидация,
независимое чтение, Test и холодные импорты; полная P8 ещё не завершена.
Оригинальные525/527 на .15 и589/590 на .8 продолжаются без изменения.
Прерванный568 требует отдельного управляемого повтора, см.
InterruptedTrainResume597-20261211.ru.md; эта hetero-партия его не заменяет.

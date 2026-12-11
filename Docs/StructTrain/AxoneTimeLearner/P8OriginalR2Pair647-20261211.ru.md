# Исходная R2пара: resource admission647 завершён

На .15 завершён metadata binder647, без запуска моделей и употребления
физических claims. Проверены два исходных prespecified условия488/521:
25мс/M4/20кГц,2получателя matrix_0/matrix_1, uniform, managed.
Различаются complete_sessions и safe_step_round_robin. Побайтово проверены
оригинальные Git source cases/candidates и runtime authority, восстановлены
и проверены все исходные historical inputs. У пары строго равны training
binding, физические параметры, Cal declaration и future Evaluation record;
planned physical keys различны из-за расписания. Новые условия не выдумывались.

Проверены exact closed full-reader646 proof/owner и Git inventory10009B,
все25production modules, scientific c1 runtime/clean SDK, полный прежний
P5receiver reference и фактический archive marker .15E. Это допуск ресурсов,
а не проверка результата обучения или самостоятельное разрешение Native.

## Ресурсы и конфиги

В существующем96GiB registry bound-runtime-control-primary-capacity-v1
атомарно выданы2tickets по8GiB. Ни capacity, ни прежние tickets/claims не
сбрасывались. До reserve_many проверено отсутствие существующих allocation
для этих cases и обоих постоянных first-claim каталогов. Сохраняется запас
всех прежних96+80+24GiB grants и64GiB headroom. На предварительной живой
проверке было24196136960B доступной RAM и1668930613248B свободного E:.
Actual Native admission обязан повторно проверить живые ресурсы перед claim.

В Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/
actual-TrainCal-inputs-v1 опубликованы точные bytes без EOL normalization:

- p8s_span25_r02_cyclic_o0_uniform_managed_seq-647.json,
  43039B/SHA891e1369d9ebd9ab1b3b7d034e388f37f380956726ed8bafdf104fa580c3e397;
  physical key cbf78575b95b9433259526ba34cacdcb90ce629f6a77864dbff5c09bc0c9bccf.
- p8s_span25_r02_cyclic_o0_uniform_managed_roundrobin-647.json,
  43084B/SHA1c9685c9fbc033df37b672496e69ccbdeea9080e7bbeef5c95ad32d71e3b9ade;
  physical key e4056def5fda3c16ae5d9c293bb79bdf9dcef7f02ecdd5f49d53016804ec0307.

Attempt names сохраняют647 независимо от будущей версии dispatcher:
p8-traincal647-n15-span25-r02-managed-{seq|roundrobin}-01.
Точный reserved ticket, admission и receiver reference находятся в raw evidence.
Первые claims ещё НЕ потреблены. Не резервировать эту пару повторно.

Существующий envelope521 сохранён: максимум312TrainCal windows/9360312root
samples, Native187200с(52ч), owner198000с(55ч); физическое окно30001отсчёт
при20кГц не сокращалось. Native6GiB/16процессов, owner8GiB/32; primary6GiB,
logs64MiB, disk floor64GiB. Future268window Evaluation имеет отдельный допуск;
не включена в эти TrainCal tickets. Подтверждённое быстрое инженерное
interleaving M2 не выдаётся за научную M4приёмку или прогноз всей R2пары.

## Фактическое закрытие binder

Source Root6ca975b0dcc250216553c1633c20fb4ed451f280 /
Bin7f8ad950cb16746e8416dc4077c933078f32f51f,
5source files, packs56090/41799B,6finite Bin scopes, server AST/ValidateOnly.
AX647-OriginalR2PairAdmission зарегистрирован единожды.
Job Local\AxoneWorker-b3ffa28f-b744-414d-a8b4-30ed708e6b9a,
PID10720/creation134414932819913098/exit134414933652739479,
2GiB/16/1800с, natural0/valid/allclosed/noforce за83.293с.
Native_executed=false, first_physical_claim_consumed=false,
scientific_dispatch_admitted=false. Все входы и runtime перепроверены после
генерации; code Root и фактические Git config blobs совпадают без фильтров.

21compact metadata/config/ticket receipts+inventory/attrs сохранены
на .15E Reviews/p8-original-R2-pair647-admission-01 и Root/Bin Attempts/p8-pair647.
Heavy data/binaries не копируются в Git. Разработка и Git publication этого
этапа локальны; исполнение binder и все проверки проведены только на .15.

## Следующее

Подготовить и квалифицировать production dispatcher для этой конечной пары:
отдельные child Jobs, точные187200/198000с limits, aggregate RAM/process cap,
RAM/disk watchdog, последовательный spawn и параллельный poll, original
capacity realm и необратимые first claims. Наличие tickets и actual config
не разрешает обходить этот допуск. После реального запуска и закрытия —
архив/quantity, full sequential/frozen646 interleaved reading, отдельные
Test/cold imports. Остальная P8, local interleaved methods, основная P7 и
10partial P6 остаются. Итоговая цель не завершена.
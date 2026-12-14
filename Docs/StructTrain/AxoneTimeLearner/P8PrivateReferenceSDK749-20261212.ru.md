# Подготовка отдельного reference-only SDK749

На .15 начато отдельное metadata/source задание749, без compiler/Native/models.
Source Root b394f719cfc21000651a5a1261e9eef69fbef76b; candidateRoot
8765214eaff4c04c3abe72f260e03130db3c1535, Pulse
cdf64ee8fed7c1e7ccf204ff463fc9d801cbb16f, Bin
0d71379ecd0f88346bb8b479e47c086347babb87, Rdk
d59225a760d62de3ebb5843a0355e8130d6d0dc0. Остальные4gitlinks точно из кандидата.

## Перенос исходников

Локальная Git metadata проверила ancestry oldRoot686→candidate876 и
oldBin e079→0d. Созданы отдельные incremental Git bundles вне репозиториев:
root.bundle9356357B/2fca0539cfff1d6e64b6adae82b0e63af37bff65e69e8fd8cc56d5271e643dd9;
Bin.bundle20604926B/1b8db60afb2ff147db1319074a0a30e417264670c7c037f8729c1b8ba5c19d1d;
Pulse.bundle2021B/e288dd258ef801dccfe870d6178fddd780a08011b87a4106ae20a24b8b887977.
Bin source ref work/axone_timelearner/749-sdk-bin-source создан без checkout.
Пакеты перенесены в C:/Projects/nmsdk-axone-control/p8-sdk749-payload-01;
точные SHA/размеры входят в Git-протокол749, проверяются до clone/fetch.
Большие bundles в Git не добавлялись; это транспорт исходных Git objects.

## Реальное задание

Stage/AST/ValidateOnly и однократная регистрация AX749-PrepareReferenceSDK
пройдены. Worker17376/creation134415352777087907,
Job Local\AxoneWorker-589ddf65-c04d-4e30-a281-ef5dea55dff6,
2GiB/16processes/3600s. Новый каталог:
C:/Projects/nmsdk-axone-sdks/p8-reference749-01.
Предварительно требуется64GiB freeC; объявлен предел16GiB/500000files.
Все8oldrepo paths/heads проверяются до clone, затем8private metadata/object
stores без alternates/hardlinks, exact gitlinks, Bin sparse и source closure.
ИсходныйSDK686 проверяется до/после и не изменяется. Git timeout600s на
операцию не даёт права на молчаливый повтор неудавшейся подготовки.

Обновление после закрытия: worker17376 FT134415352777087907 →
134415356330054952, process_error1/valid/allclosed/noforce,355.348с.
Первый clone завершился ошибкой git_operation_17: Git сообщил nesting too
deep в alternate object stores старого SDK и unable to read object
4b6998239a93273359561946708dfbd582f761d7. Это отказ транспортного маршрута
Git, а не доказанный дефект модели или повреждение всех репозиториев.
Готовый SDK не получен; компиляция, Native и новые научные claims не
начинались. Повтора не было. По указанию пользователя цель paused,
восстановление подготовки и следующие действия ниже отложены до
предварительного аудита. См. PreliminaryAudit-20261212.ru.md.

При будущем отдельном решении о продолжении, перед configure проверить инициализацию всех gitmodules в новомRoot и
согласованность8private clones. Настройки Git изменять только у нового
кандидата и фиксировать до/после; текущие и замороженные SDK не трогать.
Для нового build использовать профиль748, новые build/runtime/evidence
каталоги, ограниченный aggregate Job и повторный ресурсный preflight.
Пересобрать всех потребителей изменённой конфигурации, затем выполнить
три новых теста и штатные регрессии. НаучныйD2 до приёмкиruntime не допущен.
P7 остаётся за полным научным аудитом/отчётом и обсуждением с пользователем.

# Продолжение подготовки SDK с сохранением готового clone

530 на .14 прошёл AST2/packet2/ValidateOnly0. Worker28212,
FT134414082743932131–134414082878311289,
Local\AxoneWorker-171c0717-dd98-454c-8257-b4caffadc52a завершился
process_error1/valid/allclosed/noforce за13.457107000052929с.
Verification1113B/0955738e8cbdeaae80c882bcde8b79938fbb85de542f913df44969f098071f78.
Нейронных моделей/compiler/Native нет; оригинальный SDK не изменялся.

Новый root clone успешно создан, HEAD686 совпадает, но flatten предполагал
обязательный objects/info/alternates. В действительности Git на .14 создал
самостоятельный objectpack:72044objects,pack163521186B/idx2018304B/rev288228B,
alternates отсутствует. Это допустимый способ хранения Git-объектов.
Нельзя требовать файл механизма shared как свидетельство точного checkout.

531 требует точный закрытый отказ530 и сохраняет его root clone. Повторного
clone root нет. Перед использованием проверяются его actual toplevel,
HEAD686 и independent metadata внутри нового target. Семь отсутствующих
repositories создаются отдельно. flatten поддерживает либо собственные
objects без alternates с count-objects, либо прежний ограниченный граф
read-only alternates. Итоговые checkout/strict source_closure, восемь heads,
байты единственного изменённого backend и oldSDK неизменность обязательны
для обоих форматов. Отсутствие alternates само по себе не доказывает
полноту объектов; её проверяют успешный checkout и финальные проверки.

Остальной протокол530 сохранён: собственный Scheduler User, конечные
пакеты в own receiver,2GiB/16processes/3600с,minfree32GiB, готовый
опубликованный projectionfd6950fa без нового commit. Учёные данные,
чужие бинарники/задания и старые SDK не меняются. Compiler/Native/models/
claims запрещены; runtime/numerical/scientific admission false.
Raw530 сохраняется вместе с результатом531.531 source-only до приёмки.
Текущий .15 Test525/reader527 продолжаются, P8 остаётся до P7.

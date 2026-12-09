# Независимое чтение durable observation store

Разработка419 для первой фактической Store5(417). Ни одна модель, старый
Native23, Store5, compiler или старый source suite этим кодом не повторяются.
Новая квалификация проверяет22 новых теста на .15; до результата приёмка
не заявляется. Синтетические сериализованные fixtures не являются
наблюдениями нейронной модели.

Reader читает все файлы content-addressed окна, точные header/declaration,
полный roster и оба уровня SHA256: compressed и JSON. QtqCompress
декодируется как uint32 big-endian size и ровно один zlib stream с ограничением
выхода; обрыв, лишний stream, expansion сверх declared size, duplicate/nonfinite
JSON, дополнительные/потерянные файлы и path/reparse members отвергаются.
Ограничены compressed/uncompressed window и каждый JSON. Header не может
расширить квоту reader.

Ожидаемые requests передаются из независимого дизайна, не выводятся из
наблюдений. Проверяются packet/label/duration/grid/receiver и declaration.
Для полного окна прежний независимый reader читает все native frames,
события и общий source stream. Typed physical receiver images подтверждают
число Soma; tree_before/after и receiver_before/after хэшируются и не меняются.
Ревизия native связывается с canonical hash {tree,receiver,frequency_hz}.
Это устраняет конкретную недоказанную привязку старого Native23 для новых
durable windows; недостающие данные старого архива не восстанавливаются.

Partial capture сохраняется и проходит только файловый audit, без полного
Cal, классификации или физического binding. Намеренно повреждённые cold
copies должны быть отвергнуты; переносимая неизменённая копия должна читаться.

Ограничение исходного Store394: physical terminal/neuron events сохранены
списками, без полного ряда этих физических сигналов. Reader проверяет
их структуру и границы, но не заявляет независимую реконструкцию из frames.
Native LT frames и physical neuron events учитываются отдельно. Также файл
declaration сам по себе не доказывает момент вызова до Calculate, а images
не доказывают live ownership. Actual reader всей Store5 должен дополнительно
проверить sealed lifecycle/runtime/JUnit, original417/418 kernel witness,
compiled declarations/call order и ожидаемые cold-copy outcomes.

Source-only qualification512MiB/16process/900с: actual Store5 reading,
модели и compiler запрещены. Следом требуется отдельная фактическая привязка
к единственной closed417 попытке; ее нельзя повторять ради нового reader.
Полная научнаяP8,400 Cal и transfer/growth остаются обязательными.

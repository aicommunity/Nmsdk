# Явное чтение relocated Store без изменения первичного отчёта

У полного managed sequential reader read_parent уже есть аудит всех Train,
fresh joint, Cal, actual export/freeze и физических изображений. Но его
вызов store_report требует совпадения report.root с текущей файловой папкой.
После переноса .14C→.15E это неверно: исходный отчёт честно указывает место
создания Store на .14. Исправление не должно переписывать report/manifest/SHA
или выдавать .14 process/filesystem за .15.

Новый audit_relocated_store принимает явный original_root от вызывающего
аудитора transport/seal. Сравниваются абсолютные Windows paths исходного
report.root и переданного origin; destination должен отличаться. Проверки
kind/schema/fault/compression/counts, всех declarations/manifest bindings,
полной namespace и всех file bytes/счётчиков сохраняются. Возвращаются оба
пути и явная пометка relocation; функция сама не объявляет process ownership
или origin-transport provenance доказанными. Они остаются обязанностью caller.

read_parent получает необязательный original_store_root. Без него прежний
строгий root guard вызывается как прежде. При явном origin применяется новый
аудитор. Frozen SDK и уже исполняющиеся541/525/542 не меняются; новый reader
будет загружен из своих объявленных исходников после whole closure541.
Local/interleaved journals этим изменением не объявляются реализованными.

543 на .15 проверяет реальный закрытый Store контрольного537, уже перенесённый
и запечатанный539. Один positive проверяет original C root и actual E bytes.
Четыре отрицательных случая — неверный origin, неверный report.root, чужая
phase и изменённый written_bytes; ещё один сохраняет прежний строгий отказ
legacy store_report на несопоставленном root. Всего6 проверок, без моделей,
Native, compiler или новых claims. Исходный report и все Store bytes, весь
seal и cleanSDK проверяются до/после; primary не переписывается.

Применяется qualified526/511 helper context для типов model identity и Store,
но новые функции загружаются только в собственном reader543. Изменений
глобальных модулей действующих задач, monkeypatch frozenSDK или подмены
полей первичного scientific report нет. Worker2GiB/16/1800с.

Source543 до .15AST/фактических6checks не принят. Даже positive543 означает
только квалификацию relocation-helper; полный Train/Cal50мс будет проверен
позже на actual closed541. P8 остаётся открытым, P7 отложен.

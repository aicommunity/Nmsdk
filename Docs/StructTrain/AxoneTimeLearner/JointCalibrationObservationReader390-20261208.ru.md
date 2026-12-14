# Независимое чтение совместных native Cal наблюдений390

Добавлен joint_calibration_observation.py: он получает ожидаемые request
из отдельной декларации, не из метаданных измеренного файла. Читает каждый
отсчёт schema3/full_physical_receiver: полный roster soma, LT potential,
источник, LT output, абсолютные часы и обе native histories. Из историй с
возможным усечением буфера независимо собираются события; проверяются
полный входной пакет, опубликованные абсолютные/относительные события,
model-before/after, exact field sets и threshold source. Ответы разных
получателей сохраняются отдельно. Общая проверка1..16 получателей требует
тождественного входного потока и часов во всех их полных записях.

Потенциалы/амплитуды — условные единицы. Historical units string
model_units_SI_unverified проверяется как исходное поле, без утверждения SI.
Читатель не подбирает порог, не выполняет модель, не выводит качество
классификации и не аттестует физическое владение объектами из одного JSON.
Последняя проверка требует runtime/binding evidence. Полный independent
reader Native23 ещё должен связать этот численный компонент с JUnit,
capture/loaded files, seal, recipe и всеми физическими окнами.

## Реальная серверная квалификация

До запуска опубликованы Root962d69f1878e91df3c011a7c6d8b17b9fefbeb1e и
Bin98d218e04d4594faa5b6e6f681af1a810c30361e. Три новых Python AST и
фактически отформатированный wrapper проверены на.15; локально исполняемые
тесты/обработка не выполнялись.

AX390-Joint-Cal-Frame-Reader-Qualification-n15-01 завершился natural0,
valid/allclosed/no force за45.4948805с. FT134412263065555978/
134412263519903390. Проверки12/12,failures0/errors0/skipped0.
Проверены полный interior sample, неполное окно, фальшивые flags/events,
подменённый declared request, дубли/пропуск получателя, разные часы,
описание LT potential и сохранение независимых ответов. Модельных
вычислений и чтения ещё не появившихся Native23 данных не было.
Base SDK tracked source closure до/после совпала.

Proof456B SHA
ff55a7425a360e517092678ca5f912f404326a8a52892784571f1703f66285ff.
Source fixtures не являются результатами симуляции нейрона. Настоящие
Native23 данные ещё не прочитаны, full P8=false.

В stderr source_closure сохранены предупреждения существующего SDK о
слишком глубокой цепочке Git alternates старогоf7fd5c1e. Команды завершились,
tracked identities совпали; это не подтверждает полноту всех старых object
stores. Замороженный SDK/его конфиги не менялись ради предупреждений.

## Соседние фактические результаты

Новый artifact reader389 прошёл source declaration, AST и два non-spawning
main/worker probes на.15: natural0/valid/allclosed/no force7.5395833с,
FT134412258706540205/134412258781072566. Proof925B SHA
7f705a7ae02a155ff92dd4dd8a38c2b20372f588c9ef426942493daaf8c743de.
Actual artifact read ещё не запускался, так как whole build388 не закрыт.

Компиляция388: оба TU returncode0, link0 и список всех23 IDs получены.
17:59UTC исходные parent11060/FT134412253868665610 и worker10712/
FT134412253894021549 живы. Ожидается естественное закрытие compiler helper
VCTIP10768/FT134412254901485250 из точного MSVC14.40.33807. Успешные
Cal.obj/NativeProbe.obj/EXE не повторять ради завершения metadata.

28 raw receipts closed388preflight/389preflight/390,18633B, сохранены в
Attempts/closed-observation390-evidence-01; manifest SHA
68d46ad740120bafc679c83f5bb3b338a6304c8f636367bd7844c9be398ebe22.
Транспортные размеры/SHA проверены, bytes сохраняются через * -text.
Ранее95 raw blobs386/387 в обеих локальных копиях также сверены с HEAD
через Git hash-object --no-filters. Научные данные не переносились в Git.

P6 authority319 на17:58 сохраняет170 main full+50 local=220/310,
10 partial и80 открытых. Живые P6, publisher375 и их claims не менялись.
Рубежи полного завершения остаются в CompletionMilestones-20261208.ru.md.
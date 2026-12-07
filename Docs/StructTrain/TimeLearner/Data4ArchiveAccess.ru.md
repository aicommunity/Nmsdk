# Доступ к консолидированным данным TimeLearner

Авторитетный архив M40: `/media/user/Data/Nmsdk-StructTrainExpArchive`.
Другие Linux workers: `/mnt/disk4tb/Nmsdk-StructTrainExpArchive`.
Windows: `\\10.245.1.17\disk4tb\Nmsdk-StructTrainExpArchive`.
Проверять `archive.root.json` и фактическую доступность из нужного сеанса;
буква диска и доступ из интерактивного Explorer не доказывают доступ
из SSH/Task Scheduler. Пользовательские mounts/credentials не менять.
Новые default paths `external_archive` соответствуют этим Data4 mounts.
Явный `--archive-root` и `NMSDK_STRUCTTRAIN_ARCHIVE_ROOT` имеют приоритет;
старые immutable readers сохраняют свои прежние defaults.

## Каталоги и исходные пути

Сжатые objects лежат по SHA256 в `objects/sha256`. Named catalogues
в `maintenance/2026-12-06` содержат соответствие исходного размещения
проверенным objects. Результат проверки integrity не является новым
научным verdict. Старые абсолютные пути и Git commits не переписывались.

- `onedrive-working-documents-all-versions-a1.json`:19 210 файлов,
  включая167 редактируемых DOCX. Текущие документы остаются в
  `E:/OneDrive/Science/AI/AIMI/Doktorat-TimeLearner`.
- `host-12-closed-result-pack-a1.json`:724 непустых source cases .12,
  original roots, package files, source-control evidence и ссылки
  на четыре завершённые партии публикации.
- `host-11-closed-result-pack-a1.json`:2 717 непустых деревьев Elder;
  `host-4-closed-result-pack-a1.json`:586 деревьев, включая Data2 workspaces.
- `host-8-closed-result-pack-a1.json`:571 дерево Windows `.8`;
  `host-14-closed-result-pack-a2.json`:745 деревьев Windows `.14`.
  Попытка индекса `.14/a1` сохранена с ошибкой обработки строкового пути;
  использовать успешную `a2`. Сами published primary objects не менялись.
- `host-17-closed-result-pack-a1.json`:280 деревьев прежнего home M40.
- `local-metrics-report-cache-a1.json`:полностью восстановленный кэш
  локального `tl-metrics/Reports`,163 629 members. Он не включает
  пользовательский `E:/Science-Repo/nmsdk-git/Reports/StructTrainClassic`.

Эти имена относятся к `maintenance/2026-12-06`. Дополняющий их каталог
`maintenance/2026-12-07/support-file-sets-a1.json` содержит четыре набора
избранных loose/control/alias files `.11/.17/.12/.4`, всего2 399 members.
Все четыре набора восстановлены целиком. В каждом есть `package_files`
с refs на `result.json`, `original-paths.json`, `bundle/bundle.json` и
`bundle/primary.tar.xz`. В `original-paths.json` таблица `selected` связывает
логическое имя каждого member с прежним абсолютным путём и представлением.
Исходные тексты symlink targets сохраняются отдельно; bytes двух внешних
ссылочных деревьев Elder представлены независимыми файлами.

Форматы host-results и explicit-file-sets различаются. `consolidation_catalogue`
ищет пути в первом; он не принимает explicit-file-sets как host catalogue.
Для второго сначала материализовать четыре refs в собственный свежий
cache через `external_archive.materialize`, затем вызвать
`portable_primary.restore_native_bundle(bundle_path, fresh_output,
compatibility=RETAIN_ALIASES)`. После восстановления найти прежний путь
в `original-paths.json/selected` и использовать соответствующее логическое
имя под `fresh_output`. Не считать subset копией всего исходного дерева.
SQLite backup — согласованный исторический снимок, не live Main ledger.

Исторический `complete_host_data_consolidation=false` в исходных host
catalogues относится к их локальной границе: loose/deferred не были частью
того producer. Он не переписывается после отдельного support transfer.
Сводное покрытие и квитанции приведены в
[ведомости07.12](Data4ConsolidationFinal-20261207.ru.md). Наличие локального
XZ, завершившейся задачи или индексного JSON само по себе не доказывает
полноту публикации.

Сводная приёмка declared results —
`maintenance/2026-12-07/result-data-acceptance-a1.json`, CAS
`7d885792362fe8df72d2aa5dc04d85d21628475002dd43885aab874837d0a000`.
Она содержит refs на полную ведомость покрытия (пропусков0), статистику
шести источников и первый общий физический замер. Дополнительные replay
runtimes и окончательный замер приняты в сводном каталоге
`maintenance/2026-12-07/consolidation-a1.json`, CAS
`c0254d811681ff392bd79afe006b87aa75ef78e4f1c5c7275189cd563bb63797`. Его копия с точными значениями
хранится в [JSON-ведомости](Data4ConsolidationFinal-20261207.json).

`maintenance/2026-12-07/additional-replay-runtimes-a1.json` содержит ещё
537 полностью восстановленных деревьев runtimes Elder, M40 home и `.4`.
Это отдельный typed catalogue с `entries`, не host-results catalogue.
`data_source_host` различает одинаковые старые POSIX пути разных машин;
хост физической публикации может отличаться от хоста исходных данных.
Каждый entry содержит три package refs, restore receipt и, где сохранён,
`file_modes_reference`. Материализовать refs в свежий cache с раскладкой
`result.json`, `bundle/bundle.json`, `bundle/primary.tar.xz`, затем вызвать
`tree_primary_bundle.restore(result_path, fresh_output, restore_links=True,
archive_root=...)`. До этого зарезервировать реальный package+expanded
бюджет: полный Elder packet раскрывается в13 938 836 184 байта.
Прямой `tree_primary_bundle.restore` не выполняет Main admission:
его обеспечивает вызывающий runner. Default8ГиБ команды
`consolidation_catalogue` не определяет достаточный бюджет этого entry.

`consolidation_catalogue` читает host-results catalogues. Пример поиска
с Linux из дерева текущих Scripts:

```text
python -B -m Scripts.StructTrain.TimeLearner.consolidation_catalogue /mnt/disk4tb/Nmsdk-StructTrainExpArchive/maintenance/2026-12-06/host-12-closed-result-pack-a1.json /home/user/Nmsdk-experiments/readbacks/Jump12-final-ClassicNs-Fast3-native-threshold-20261205-r1-native
```

Та же команда с `--output /path/to/fresh-cache --archive-root
/mnt/disk4tb/Nmsdk-StructTrainExpArchive` восстанавливает полный case и
возвращает путь к запрошенному исходному файлу/подкаталогу в новом дереве.
На Windows передавать UNC archive/catalogue и новый локальный output;
исходный `source` сохраняет старый POSIX путь либо Windows drive path
из каталога. Не менять source path на предполагаемый новый абсолютный путь.

Поиск выбирает самый конкретный original root. При двух версиях одного
root с одинаковой специфичностью требуется `--case-id`; молчаливого
выбора «последней» попытки нет. Неизвестный путь, `..`, отсутствующий
member, повреждённый hash и неизвестная схема дают явный отказ.

До восстановления проверяются все package refs, привязка original roots,
inventory и expanded budget. По умолчанию разрешены8ГиБ expanded,
8ГиБ package и250000 files. Увеличение должно сопровождаться реальным
резервом диска/памяти исполнителя, включая compressed cache; CLI не
заменяет Main/host admission. `--maximum-expanded-bytes` меняет только
явный expanded limit. Для .12 сохранять минимум32ГиБ свободного места.

Восстановление создаёт отдельные `package` и `expanded`; source paths
и archive objects не меняются. Output должен быть свежим, вне `.git`
и canonical archive. Удалять такой кэш можно после окончания чтения
и проверки его принадлежности текущему заданию.

Внутренние file aliases можно восстановить с `--restore-links`.
Без флага используется независимое представление файлов, все исходные
байты сохраняются. Это не checkpoint работающего процесса и не обещание
сохранить все атрибуты файловой системы или состояние компонентов.

В частности, regular-file restore не возвращает автоматически POSIX
execute bits и не перенастраивает абсолютные пути в `.ini`. Перед запуском
восстановленного runtime применить сохранённые modes, если они записаны,
либо штатную установку SDK; затем заново выполнить runtime preflight.
Сохранность executable bytes и готовность запустить его — разные проверки.
Восстановление для анализа CSV/JSON/DOCX не требует запуска модели.

При явном `preserve_known_links=True` wrapper `result.json/schema2`
сохраняет также внутренние directory aliases и проверенные внешние ссылки
именно на CAS-объекты авторитетного архива. Произвольные внешние ссылки
не разрешаются. Использовать для восстановления `result.json`, поскольку
bare `bundle.json` описывает только регулярную часть пакета. Внешние bytes
включаются в expanded budget и проверяются полным SHA; по умолчанию они
материализуются независимыми файлами. Без `--restore-links` directory alias
не создаётся, что явно отражается в receipt. С флагом старые абсолютные
ссылки переводятся внутрь нового собственного дерева; исходные пути не
используются для записи. Кэш внешних объектов также принадлежит restore.

`tree_primary_bundle.verify_stream` принимает `archive_root` и умеет читать
retained `.archive.json` после удаления подтверждённого compressed cache.
Такое удаление не удаляет само содержимое, доступное по CAS-reference.

## Старые refs Data2 и замороженные инструменты

07.12.2026 удалены 399 проверенных compatibility copies Data2, 2 520 707 002 байта. Их авторитетные копии находятся на Data4. После удаления все 399 исходных refs schema2 прочитаны штатным `external_archive.resolve` с Data4 с повторной проверкой полного SHA256. Старые JSON refs и Git commits не менялись.

Таблица `relocations/data2-53aa6baa-14da-4688-b16c-7bbd52b8dae3.json` связывает старые refs с проверенными объектами Data4. Для актуального reader доступ к Data2 этим объектам не требуется. Замороженный старый инструмент без поддержки relocation запускать с заранее материализованным собственным compatibility cache; наличие объектов на прежних путях Data2 больше не обещается. Замороженные SDK не исправлять на месте.

Удаление относится к указанному CAS inventory, а не ко всему диску Data2. Его marker, другие каталоги и рабочие данные сохранены. Квитанции и ограничения: [удаление дублей Data2](Data2DuplicateRetirement-20261207.ru.md).

## Перед удалением копий

1. Проверить завершение исходных владельцев и отсутствие текущего
   использования дерева. Истечение lease не подтверждает закрытия.
2. Проверить package refs, полное соответствие member hashes и доступность
   authoritative objects; сохранить old-path mapping.
3. Провести восстановление репрезентативных данных production reader.
4. Сохранить квитанцию и обновить текущие ссылки/инструкции.
5. Удалять только подтверждённую копию/собственный cache. Для точных
   исторических дублей Data4 допустим read-only hardlink с сохранением
   обоих имён и журналом. Для будущих изменений сначала создать отдельный
   файл; нельзя делать chmod+write общего inode.

Axone и другая работа пользователя не входят в область этой очистки.

## Публикация крупных закрытых пакетов

`archive_batch_publication` сохраняет grant/schema1 с пределом2ГиБ.
Явный grant/schema2 допускает до8ГиБ в одной партии; прежний worker
с поддержкой только schema1 откажет новому grant. Формат CAS-object и
первичных данных не меняется. Причина расширения — реально полученный
пакет `.4` `cache/timelearner`, чей единичный XZ уже превысил2ГиБ.

Координатор M40 до публикации удерживает Main lease на фактическую сумму
выходов и временных копий: `max(256MiB, 2*sum(items.bytes)+128MiB)`.
Предел8ГиБ не подменяет этот резерв или свободное место. Источник
подтверждает все размеры и полные hashes, координатор проверяет foreign
writer closure и все destination objects перед release/publication.
Лимиты партий, исполнителей и восстановления остаются разными величинами.
Большой пакет может требовать явного увеличения restore limits и отдельного
реального резерва; транспортный допуск не обещает возможность распаковать
его на любом исполнителе. Источники до подтверждённой публикации сохранять.

Реальная партия3 770 738 544 байта опубликована с grant/schema2;
каталог-квитанция
`306e6f033d75a800dd715a76747c4e3c1bd3306b6c277e62de2801503c06a6c7`.
Destination hashes и закрытие writer проверены. Это выполненная проверка,
а не вывод из одного разрешённого предела8ГиБ.


## Очистка исходных копий 07.12.2026

На Elder, M40, `.12`, `.4`, `.8/.14` и в локальном служебном Reports завершены основные и дополнительные проходы. `original_source_roots` в каталогах — исторические адреса; сохранность исходных директорий после очистки не обещается. Восстанавливать необходимые пакеты через `consolidation_catalogue.restore_source`. См. [приёмку и CAS refs](CompletedNodesCleanup-20261207.ru.md). Рабочие Git/SDK, реестры и документы сохранены намеренно.

Окончательная приёмка после удаления исходных копий и дублей Data2: `maintenance/2026-12-07/consolidation-after-retirement-a1.json`, CAS `8cd4a84360b034a24768856aab9edb0badaacb02ff0063f2da05f3a5f4ab871e`. Актуальная физическая разбивка и границы учёта — в [итоговой ведомости](Data4ConsolidationFinal-20261207.ru.md).

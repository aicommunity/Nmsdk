# DendrTimeLearner-2

Исследование выполняется по [принятому плану](ResearchPlan-20261207.ru.md).
Основная частота2000Гц; контроль20000Гц назначается до Cal/Test по численному
допуску или валидному результату ограниченного обучения. Подготовка данных
и успешное выполнение unit-проверок не являются научным Train/Test.

## Раздельное хранение

[Конфигурация этой машины](StorageConfiguration-20261207.json) содержит
study/archive/storage identities. Основное размещение новых тяжёлых данных —
E:/Nmsdk-DendrTimeLearner-2-Data; дополнительная копия — отдельный каталог
Data4 M40. E: иY: отображают один SMB-том. Legacy архив используется для
чтения исторических источников и не заменяет новое хранилище.

Проверяемая подготовка через общий CLI:

```text
python -B -m Scripts.StructTrain.TimeLearner dendr-study initialize-storage CONFIGURATION NEW_RECEIPT
python -B -m Scripts.StructTrain.TimeLearner dendr-study verify-storage CONFIGURATION NEW_RECEIPT --source CLOSED_FILE
```

Команды не выполняют нейронную модель. Config identities задаются до создания
маркеров и сверяются при каждом обращении. Повторный запуск не усыновляет
чужой непустой корень. Новые refs/schema3 требуют явный ArchiveContext;
они не разрешаются через legacy defaults. Чтение схем1/2 сохранено.
Новые grants/schema3 содержат study_id, archive_id и target_storage_id;
предельная партия8ГиБ. Резерв диска и подтверждение закрытия foreign writer
обеспечивает production coordinator; сама квитанция публикации их не заменяет.

Для compact_native_primary/schema2 метод restore_native_bundle принимает
archive_root=ArchiveContext. Для старого source-envelope сначала материализовать
весь пакет: его прямое чтение через новый контекст явно отклоняется.

## Git и исходники

Root worktree и семь дочерних веток изолированы от пользовательской копии.
В дочерних private Git-базах зафиксированы shallow boundaries принятых
gitlinks. Физические Core/Tests и новые конфиги материализуются sparse checkout;
перед замораживанием SDK обязательно включить и проверить весь нужный scope.
Сохранённые source-alternates.saved не подключены к новой Git-базе.

Первые попытки checkout выявили длинные Windows paths и неполный старый
object cache. Их нельзя скрывать чистым status. Исправленные private snapshots
получены отдельно из origin, Git/SDK пользователя не ремонтировались.

## Текущее выполнение

Журнал находится в C:/OneDrive/Science/AI/AIMI/Doktorat-DendrTimeLearner-2.
Следить за CURRENT-STATUS.ru.md и датированными JSON-квитанциями. Native
запуски разрешаются только после собственного admission и реальных резервов.

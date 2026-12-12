# Проверка samples до текстового экспорта

Продолжение [плана R1–R4](NeuroModelerRecordingReductionPlan-20261206.ru.md).
В заданиях Train/Probe с явной recording envelope EvidenceWriter вычисляет
SHA-256 каждого фактического capture point до выбора CSV/nmrec writer.
Старые задания без envelope этот механизм не включают.

Запись digest: trial ordinal uint64, фактическое время binary64, stimulus
binary64, все Soma channels binary64. Все числа little-endian; каждый sample
имеет одну и ту же объявленную ширину. Порядок samples и trial ordinal
включены в hash. Ни форматирование, ни восстановление времени из частоты
не используются. Signed zero и payload NaN сохраняются побитово; это не
ослабляет физические validators. Предел этой вспомогательной строки —
10000 физических Soma channels, отдельный резерв до 80024 байт на writer.
Сама обязательная trace ограничения в четыре канала не получает.

После закрытия observations создаётся один подписанный prefix+capture.json
на группу EvidenceWriter, вместе с прочими execution artifacts. Baseline
и основная probe получают отдельные записи. Число файлов не зависит от
числа samples. Старое имя основного probe JSON/CSV не угадывается из digest.

Для следующей A/B обе стороны используют явную envelope: legacy и nmrec-v1.
В обеих выполняется одинаковая дополнительная работа SHA. Сравнение digest
проверяет исходные samples до текста; отдельное сравнение packet/snapshots
проверяет решения и физическую модель. LT и истории событий требуют своих
проверок: данный digest их не изображает.

Добавлены native IDs:
- NativeRecordingCapture.PreTextDigestPreservesAllBinary64BitsAndTrialOrder;
- NativeRecordingStatistic.StandaloneSessionsCloseAfterReset.

Ранее проваленный SharedDoubleIntShapeResetAndFailureBoundary исправляет
только время жизни QJsonValueRef в самом тесте. SDK-a5 оставлен неизменным;
для повторного запуска нужен новый SDK. Успешная компиляция не считается
исполнением этих новых native IDs.

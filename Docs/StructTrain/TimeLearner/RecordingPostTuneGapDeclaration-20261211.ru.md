# Адресная проверка PostTune streaming peak

Реальный Console producer attempt Recording-Producers-20261211-a3 выполнил
Classic Train legacy/new и PostTune legacy, но PostTune nmrec завершился
post_tune_status=failed, reason=missing_post_tune_peak. Контейнер закрыт,
recording status valid; это ошибка consumer, а не ошибка физической записи.

Причина: NativePostTuneTransaction::MeasureGap перебирал только o.samples,
который в streaming режиме пуст. Теперь общий MeasureNativePostTuneGap
использует NativeRecognitionSampleCursor для vector и bound reader.
Порядок сложения Soma, выбор полного maximum и min(target)-max(foil),
проверки finite и прежние причины отказа сохранены. Схема записи, частоты,
окна, допуски, поиск и physical Calculate не меняются.

До нового native запуска объявлен ID
NativeRecordingPostTune.VectorAndBoundReaderHaveSameGapAndRejectBadCounts.
Техническая fixture сравнивает LT/SomaSum gaps с независимыми ожидаемыми
числами1.5/2.25; declared0/2/4 против трёх фактических samples отвергаются.
Новый focused набор должен содержать33ID вместо32; пропуски не PASS.
После сборки обязательны реальные восемь Train/PostTune A/B jobs и перенос
результатов с повторным audit; один pure gap test их не заменяет.

Пока новая Pulse-версия не собрана и эти gates не пройдены, полная R1–R4
приёмка и target integration запрещены. Предыдущие failure attempts сохраняются.

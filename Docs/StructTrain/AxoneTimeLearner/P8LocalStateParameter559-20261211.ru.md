# Динамическое состояние teacher и статический ModelIdentity — 559

558 закрыт с техническим отказом reader: worker7596,
creation134414322162925823→exit134414322284610320,
Job `Local\AxoneWorker-d3202af3-2ad2-43dd-878a-34126b052fbd`,
return1/valid/allclosed/noforce,12.180с; KeyError `StateGeneration`.
Модели и первичка не запускались повторно и не менялись.

Причина — неверное требование reader к статическому снимку.
NDatasetBase.h объявляет Iteration/Delay/LoopSamples/AdvanceSampleAfterBurst
как ptPubParameter, а StateGeneration/TimeGeneration/ResetDelay — ptPubState.
ModelIdentity.cpp сериализует в parameters только ptParameter.
В559 проверяются действительные typed параметры, а отсутствующие
динамические состояния не фабрикуются и не выдаются за независимый снимок.
Native TeacherControls проверяет режим на каждом sample; reader отдельно
проверяет измеренную единственную teacher-пачку и весь delivered feedback.
Нормализация Frequency/Delay генератора остаётся явно объявленной.

558/его closed owner сохраняются. Новая попытка559 повторяет только
чтение неизменной первички: все512paired local Train окон,
480actual batches, phase/certificate557, typed auxiliary context,
withheld-journal controls и полный managed50 regression vs accepted547.
Тот же scope33checks, .15 2GiB/16/14400с, производные≤64MiB;
source до AST/actualrun не принят. Полная современная P8 coordinator/cleanup
приёмка и новый P8 local Native этим не утверждаются.

Действующие525/527/551/554/555 и SDK не меняются. Full P8 открыт, P7 отложен.

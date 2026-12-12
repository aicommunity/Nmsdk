# SaveProject / History.xml: фактический состав

Основание: требование сохранять каждую логическую save point исходного
[плана R0–R4](NeuroModelerRecordingReductionPlan-20261206.ru.md).

Проверены UApplication::SaveProject и FixSavePoint в Rdk. В этой версии
History.xml **не содержит модели, state, XML snapshots либо копий файлов
проекта**. FixSavePoint увеличивает History.Size и добавляет save_point_N с
UserName, UserId и Time. SaveProject отдельно сохраняет модель, параметры,
опциональные states, конфигурацию проекта и затем весь History.xml.

Удалять повторяющиеся UserName/UserId или объединять save_point_N нельзя:
это отдельные логические операции сохранения, даже если время совпало до
секунды и физическая модель не менялась. Дедупликация models в recording job
не должна менять эту историю. Действующий R0 сохраняет исходные байты файлов
и logical paths; nmrec ArtifactRef/materialize также сохраняет точные bytes.

Таким образом, предположение о больших повторных embedded models внутри
History.xml на проверенной базе не подтверждено. Новый формат History.xml
либо изменение механизма SaveProject ради этого предположения не вводятся.
Повторы модельных exports рассматриваются отдельно через transport schema2.
Это аудит кода, не performance-замер больших исторических корпусов и не
подтверждение полноты ещё не перенесённых audit/PostTune writers.

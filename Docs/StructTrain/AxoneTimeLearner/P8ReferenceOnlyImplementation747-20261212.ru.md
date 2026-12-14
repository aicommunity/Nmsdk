# Исходник диагностического reference-only режима747

## Изолированная библиотека

Создана отдельная Git рабочая копия PulseLib:
C:/Users/Bakhshiev/.codex/worktrees/axone-reference747/Nmsdk-PulseLib.
Ветка work/axone_timelearner/747-reference-only-diagnostics от точного
D1Pulse a4ea9b145a6b2c2e69aa45d251c915b26b06f4b4, с проверенной ancestry
axone_timelearner. Commit cdf64ee8fed7c1e7ccf204ff463fc9d801cbb16f отправлен
в origin. Прежняя рабочая копия, её branch/head и замороженные SDK не изменены.
Попытка attach_worktree к чату выполнена; приложение отклонило submodule
worktree с ответом Choose a registered linked Git worktree. Регистрация
самим Git и правильный show-toplevel подтверждены; это не блокировало исходники.

## Реализованные ограничения

В конец AxoneLocalTrainingConfig добавлены diagnosticReferenceOnly=false
и teacherAmplitude=1. Значение0 допускается только при явно включённом
reference-only и PhysicalTeacher; нечисловые и остальные амплитуды запрещены.
Последовательный координатор допускает такой режим только для одного
получателя/одного item, feedback cohort явно не поддерживается.

Генератор учителя сохраняет класс, связи, длительность/время импульса;
Amplitude берётся из конфигурации. TeacherControls сверяет с объявленным
значением, сохраняя прочие проверки. Обычный режим с прежними defaults
сохраняет амплитуду1; прежние поля Report при нём не расширяются.

Diagnostic Next не выдаёт вторую presentation; Finish после первого полного
CapturingReferences/input0 записывает отдельный diagnostic journal и
завершает состояние DiagnosticReferenceOnly. Сохранность пачки остаётся
измеренным полем, её отказ не выдаётся за successful training. FeedbackCoverage
не является условием успешной teacher-driven тренировки, поскольку режим
вообще не выдаёт training credential и никогда не переходит к LocalPlasticity.
Дополнительный guard запрещает Apply, IsTrained явно возвращает false.
Новые report fields diagnostic_reference_only/declared_teacher_amplitude/
local_updates_allowed/training_credential_allowed появляются только в диагностике.

## Тесты и границы готовности

В Root Tests/Integration/Libraries/Test_PulseLib_AxoneLocalTraining.cpp добавлены:
- отказ нулевого учителя без диагностического режима;
- реальное полное окно с нулевым учителем:601samples на fixture2000Hz,
  нулевая фактическая обратная связь, неизменные delays, нет второго окна,
  нет learning/edit journal/certificate;
- отказ изменения объявленной нулевой амплитуды после подготовки окна.

Эти тесты пока НЕ скомпилированы и НЕ выполнены. Их fixture не заменяет
научный50мс/20000Hz D2. git diff --check пройден; это проверка исходников,
не серверная приёмка реализации. Новых моделей в этом шаге не было.

Добавленные поля меняют layout C++конфигурации. Следующий серверный runtime
требует пересборки всех потребителей изменённого заголовка; нельзя подменить
один DLL под старые OBJ и объявить ABIсовместимость. Создать новый SDK/root
candidate с явным Pulse gitlink, проверить библиотеку, все три новых теста,
штатные teacher/activity регрессии и прежнюю source/runtime closure.
До независимой приёмки новые коммиты не merge в axone_timelearner.

После этого подготовить source D2/конфиг/отдельный claim и проверить
quiescent Reset перед Stop после сохранения окна. Исходный740не повторяется
ради cleanup. Численная сопоставимость нового runtime и контрольной
амплитуды1 не доказана данным исходником. P8 продолжается, P7 удерживается
до полного аудита и обсуждения промежуточного отчёта.
# Доступные Cal-наблюдения и недостающая физическая привязка

Этап416 не снимает требование полной физической привязки и не закрывает P8.
Он исправляет ошибочное сравнение различных величин в reader415:
receiver image hash и native observation revision hash имеют разные scopes.
Compiled AxoneArborRecognitionCapture::Revision хеширует
{tree:tree_sha256,receiver:receiver_sha256,frequency_hz:2000}.

Старый23 engineering Cal archive не сохраняет tree fingerprint/image.
Все его доступные frames, source/response events, journal digests,
characterization proposals и threshold before/after images могут быть
прочитаны независимо. Однако их полную composite-привязку без дерева
подтвердить нельзя. Заполнение неизвестного hash или повтор старой модели
не используется как обход этого недостатка.

Новый явный режим проверяет только доступные временные инварианты:
одинаковые composite revisions в двух Characterization windows, одинаковые
после единственного threshold edit и согласованность изменения revision
с изменением физического receiver image. Это необходимые условия,
не независимая реконструкция composite hash. Typed soma2 и строгая
проверка изменения только LTZone.Threshold сохраняются.

Result различает available_evidence_reading_complete и
physical_binding_complete. Даже при полном доступном чтении пятиCal
последний остаётсяfalse, missing_binding_inputs содержит
persisted_tree_fingerprint, а общий physical_reading_complete не повышается.
Ни эти temporal checks, ни положительные JUnit не объявляются полной
научной приёмкой. Для будущей полной P8 нужны новые durable physical windows.

Четыре новых targeted tests проверяют неизвестную привязку, временные
подмены, неизменность legacy receiver-hash режима и невозможность поднять
physical gate при complete=true доступного reader. Старые10/7/16 suites
не повторяются. Один1GiB/16process/14400с job затем читает прежний архив
с реальными closed415/396 refs. Source/owner/job/output namespaces новые.
До результата код не считается проверенным.

Original396/413/414/415, null models,22/23 JUnit и отрицательный active2
сохраняются. Полная физическаяCal-привязка остаётся требованием; Store5
и дальнейшие научные исследования должны обеспечить недостающие данные.
P7/16740, полнаяP8, интеграция и финальный отчёт не сокращаются.

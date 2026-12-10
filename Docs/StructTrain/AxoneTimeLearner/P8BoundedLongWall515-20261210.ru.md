# Явный ограниченный режим длительного Windows Native

Принятая514 показала17/17 source tests и сохранила10configs274905байт,
но actual Windows backend ограничен86400с. Полные declaredTrainCal maxima
при текущем измеренном темпе требуют prospective108000/187200с дляr1/r2;
Evaluation учитывается отдельно. Обрезать эти протоколы таймаутом нельзя.

Source515 добавляет явную policy bounded_7day_v1 и maximum604800, обе как
строковые build flags хешируемого runtime. Без policy сохраняется86400с.
Неизвестная policy, конфликт cap, bool/NaN/Inf/выход за пределы отвергаются
до создания процесса. Указанный конкретным caller deadline сохраняется;
604800 является потолком, а не обязательной продолжительностью задачи.
Memory/process caps, kernel identity, DLL capture, cancellation/timeout,
lock и cleanup source не меняются. Точное обратное применение feature к
новому source должно дать26001 исходных байт/SHA27bc6dfa… frozen backend.

Новая qualification содержит9 tests и четыре настоящих owned Python
children: быстрый natural exit при108000/187200с, cancel после настоящего
старта при604800с и реальный timeout при коротком5с. Большие сроки не
выжидаются искусственно. Неверные варианты не создают child/output.
Это process fixtures, а не NeuroModeler/Train/Cal/Test/GTest. Ранее успешные
backend suites и научные опыты не повторяются. Каждая actual closed identity
и result сохраняются, даже если итог qualification отрицателен.

Проверка идёт в новом bounded2ГиБ/16/1800с outer Job. SDK686/backend и
живой Cal510 остаются прежними; новый модуль загружается как отдельный
qualified fixture module, не заменяя production backend действующих задач.
Новая policy ещё не квалифицирована. После её приёмки нужен отдельный
frozen SDK/runtime с точным backend binding и проверкой настоящего Native
gate; fixture success не разрешает научный запуск и не объявляет весь P8.
Для .8/.14 дополнительно нужны runtime/profile/численная приёмка.
Полный P7 остаётся отложенным до P8.

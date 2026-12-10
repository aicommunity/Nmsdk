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

## Фактическая приёмка515

После .15 AST4/packet2/registrar0 задание зарегистрировано один раз.
Worker2436,FT134413952774838687–134413953110068035,
Local\AxoneWorker-4de8a9ea-09ad-4caf-920e-2dc36035cd48 завершился natural0/
valid/allclosed/noforce за33.5414230999304с. Verification956байт/
786ff60fbe26ad9a02363d58c1ebc03998cbc5a6ed44a6b6775a7a01ca6a43e8.
Все9tests прошли без пропусков. Четыре действительных Python children
закрылись: два completed, один cancelled после своего marker и один timeout.
Kernel identity, runtime binding и limits/results сохранены. Это проверяет
допуск больших declared budgets и сохранность управления процессом;
не заявляется фактическое семисуточное исполнение.

Новый backend26623байт/b526c4ee7fccc3271752bcb7f120a6a78a9a74f4124b09e93992eb4808f9de58.
Source equivalence подтверждена: после обратного удаления policy helper и
замены одного wall predicate получены ровно прежние26001байт/27bc6dfa…;
остальной production backend неизменен. SDK686/его backend и original
Cal510 не менялись.58raw95961байт compact qualification/fixture evidence
с manifest/attrs сохраняются в обоихGit. Новых моделей/GTest/compiler/
scientific claims не было. scientific_runtime_admitted=false: следующий
шаг — отдельные frozen SDK/runtime и actual Native gate admission.

# Адресная числовая диагностика

Продолжение [плана R1–R4](NeuroModelerRecordingReductionPlan-20261206.ru.md).
Дополнительная runtime capability — addressed-component-numeric-v1.
Старая nmrec-v1 capability сама по себе не разрешает такой запуск.
По умолчанию список components пуст; обхода компонентного графа и чтения
дополнительных properties в этом режиме нет.

Адрес задаётся от корня фактической модели: $.Owner.Neuron.Soma1.
Непустой список, положительные maximum_bytes и maximum_model_seconds
обязательны. Отсутствующий компонент, отсутствие доступных числовых полей
или превышение бюджета описателей отвергаются до Calculate. На каждой
новой физической observation адреса заново связываются с текущим графом;
старые component pointers не переиспользуются для нового native graph.

Сохраняются фактические registered parameters/state/input/output типов
double, int32, bool, MDMatrix<double> и MDMatrix<int>. Bool кодируется int32.
Остальные типы не преобразуются в придуманные числа: они перечисляются
как unsupported_native_property_type. Пустая матрица отмечается недоступной
в соответствующих capture points. Это числовая диагностика, не dynamic
checkpoint и не полный сериализованный объект приложения.

Capture выполняется синхронно в уже существующих onSample callbacks Probe,
Train и recognition, с их фактическим timestamp. Getter не вызывает Build,
Reset, Calculate или создание LTMembrane. Изменение shape закрывает старую
диагностическую observation и создаёт новую schema. Идентификаторы run и
порядковые номера общего контейнера продолжаются.

maximum_bytes измеряет несжатые typed value bytes плюс8байт timestamp на
каждый записанный sample каждого диагностического поля. Schema/lifecycle
metadata ограничены отдельными лимитами общей сессии; это не лимит полного
размера контейнера или всех файлов задания. maximum_model_seconds — сумма
положительных разностей фактических capture timestamps со времени первого
sample; переход часов назад при Reset не возвращает потраченный бюджет.
При превышении лимита дальнейшие диагностические samples не создаются.
Причина фиксируется отдельно; обязательные trace продолжаются.

Описатели источников ограничены min(128KiB,buffer_bytes/8), включая запас
под функции и имена. Не более256 источников. Дополнительные schemas не
занимают последние64 schema IDs и вторую половину metadata budget общей
сессии. В buffer admission сохраняется запас ещё для8 обязательных потоков.
Исчерпание этих ресурсов закрывает только диагностику. Лимиты общей wire
сессии сохраняются; диагностика не предоставляет неограниченную ёмкость
для будущих изменений shape обязательных UStatistic.

recording-diagnostics.json содержит counters, причины остановки и недоступные
поля. Python audit повторно вычисляет число samples и typed bytes из wire,
проверяет адреса и верхнюю границу model-time каждого поля, затем связывает
их с effective policy и status. Подмена counters с пересчитанными file hashes
не проходит. Scientific verdict диагностика не выдаёт.

Проверены адресные C++ contracts (byte/model-time quotas, Reset, большая shape,
schema exhaustion с32 последующими обязательными revisions, отказ source)
и Python negative wire controls. NativeRecordingDiagnostics требует отдельного
запуска в новом SDK; его компиляция не считается native acceptance.

# Проверка вычислительной среды / Compute environment

## RU

Рассмотрим общий проект на основе Fig5. Один исследователь выбирает два сегмента сомы, другой три. В обоих случаях меняется только `CSNM.Ns`. У второго нейрона `IaF.Ns` остаётся равным единице. Условия исходной публикации при этом изменены. Вариант проекта имеет собственное обозначение `project:variant:Fig5Segments` и не учитывается как воспроизведение рисунка статьи.

### До начала расчёта

1. В пустом каталоге запустите `NeuroModelerConsole --portal-capabilities <абсолютный_путь_каталога>`. Программа создаст отдельный файл `capabilities.json`. Для этого программа инициализирует собственный реестр без открытия проекта. Повторный запуск в занятом каталоге отклоняется.
2. Сверьте контрольную сумму исполняемого файла с `engineSha256`. Для Fig5 требуются три класса. Генератор `NPGenerator` задаёт два импульса, два экземпляра `NArticleNeuron` реализуют сравниваемые модели, а `UStatisticDoubleMatrix` регистрирует сигналы. Нулевой код выхода означает, что отчёт сформирован. При значении `false` хотя бы у одного класса расчёт недоступен.
3. Проверьте происхождение копии. В записи эксперимента указаны редакция проекта, отпечатки переданной версии и вычислительной среды, число сегментов и амплитуда. Идентификаторы хранятся десятичными строками. В отдельном снимке сохранены пять файлов с единым окончанием строк LF. При повторном чтении замену числа сегментов в двух файлах XML обращают в памяти и сверяют все пять исходных контрольных сумм.
4. После открытия рабочей копии и сброса консоль проверяет фактические связи, начало отсчёта и состояние обоих нейронов. Сопоставляются структура и параметры, число каналов и готовность конфигурации. Это последняя проверка до первого такта. Наличие класса в справочнике ещё не гарантирует, что соответствующая модель загружена правильно.

### Отдельные испытания

Сетевые испытания включаются параметром CMake `-DNMSDK_PORTAL_NETWORK=ON`. Для них нужны OpenSSL версии 3, Qt Network, Python и консольная программа OpenSSL. Если она отсутствует в пути поиска, укажите её в `NMSDK_TEST_OPENSSL`. При использовании динамических библиотек они должны быть доступны исполняемым программам.

После конфигурации основного проекта с `BUILD_TESTING=ON` соберите цели `NeuroModelerConsole`, `Fig5SegmentsTest`, `PortalPartialConsole` и `ComputeTransportTest`. Запустите из каталога сборки следующие проверки.

```sh
ctest -C Release -V -R '^ResearchPortal[.]Network[.](Transport|Segments|MissingClass)$' --no-tests=error
```

| Проверка | Как трактовать результат |
| --- | --- |
| Transport | Из одиннадцати обращений обработчик получил пять разрешённых. Проверяются взаимное удостоверение сторон, адрес и отпечаток сервера, список участников, границы объёма данных и отложенный ответ. Сертификаты на время проверки создаются в отдельном каталоге. |
| Segments | Контрольные суммы двух временных рядов выведены раздельно. Во всех 3 200 тактах должны совпасть время, импульс и сигналы IaF. В первом выходном сигнале CSNM требуется измеримое различие. |
| MissingClass | Из тестовой сборки исключена регистрация `NArticleNeuron`. Описания компонентов оставлены на месте. Проверяется отказ и при чтении реестра, и при прямом запуске. У отклонённого запуска нет вычисленных тактов. |

Сверяйте наличие всех трёх строк в отчёте. Запуск Transport на одном компьютере проверяет обмен по локальному адресу. Отдельно проверяются выбор вычислительного сервера, права на проект и поведение при потере связи. Результат с двумя значениями числа сегментов не позволяет делать выводы обо всём диапазоне параметров.

## EN

Two independent Fig5 copies change only `CSNM.Ns`, to two and three soma segments. The integrate-and-fire neuron keeps one segment. These runs refer to project variants. The publication record and personal training progress remain separate.

Configure the root build with `BUILD_TESTING=ON` and `NMSDK_PORTAL_NETWORK=ON`. Build the four targets listed above and check that all three named tests run. The empty-directory probe `NeuroModelerConsole --portal-capabilities <absolute-directory>` reports the actual registry and executable digest. Its exit code alone is insufficient. Verify all class flags. The negative fixture omits the article neuron registration. The worker must stop before tick zero. The transport fixture uses temporary certificates and the loopback address. A separate test must exercise the selected network host.

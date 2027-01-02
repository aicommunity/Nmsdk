# Сверка двух установок Full в локальной сети

## RU

[Протоколы испытаний](../Docs/ResearchPortal/NetworkTrials.md) относятся к конкретным внутренним сборкам. Используйте две заранее выбранные машины, независимые контрольные суммы архивов и индексов и приватный канал управления каждой машиной. В штатной программе остаётся реализация на C++. Python на стенде устанавливает доверенный комплект в отдельную временную папку, вызывает программы, прерывает службу и сверяет результаты.

### Подготовка

На каждой машине понадобятся OpenSSL, Python и одинаковая проверенная редакция следующих файлов из исходного дерева. Сохраните относительные пути.

- В `Packaging` нужны `accept_network.py`, `accept_full.py`, `layout.py`, `launcher_pair.py`, `native.py`, `packages.py`, `plans.py` и `release.py`.
- В `Scripts/ResearchPortal` нужны `dispatch_integration.py`, `network_inspect.py`, `network_recovery.py`, `network_shared.py`, `network_transport.py` и `smoke.py`.
- На управляющей машине нужны `Packaging/coordinate_network.py` и `Packaging/layout.py`.

На каждой машине выберите локальную папку для временной установки вне исходников и рабочей установки. Укажите адрес выделенного сервера в частной сети. Порт 0 означает, что номер выберет система. Один и тот же номер используется до и после остановки службы. Если выделен конкретный разрешённый порт, передайте на обеих сторонах одинаковый номер. Настройки брандмауэра не меняются сценарием.

### Запуск

Выполните два процесса с аргументами по образцу ниже. Вместо `ROLE` на сервере передайте `serve`, на рабочем месте `client`. Пути, вариант поставки и обе суммы укажите для своей системы. Для Windows можно передать `--openssl-config` с полным путём к соответствующему `openssl.cnf`. Это настройка только дочернего испытательного процесса.

```text
python -I -B Packaging/accept_network.py ROLE --address 192.168.10.12 --port 0 --target linux-x64-qt6 --scratch /tmp --full /medium/Full.zip --archive-sha256 ARCHIVE_SHA256 --approved LAYOUT_SHA256 --openssl /usr/bin/openssl
```

Контроллер соединяет два процесса. В примере `server_args` и `client_args` — подготовленные оператором списки аргументов запуска на соответствующих машинах, включая используемое на стенде средство удалённого запуска. Пример выполняется из каталога `Packaging`. Для передачи управляющих сообщений нужны двоичные потоки без эмуляции терминала. Диагностический поток оставьте отдельным.

```python
from pathlib import Path
from subprocess import PIPE, Popen
from coordinate_network import coordinate
from layout import document, write_new

with Popen(server_args, stdin=PIPE, stdout=PIPE) as server, \
     Popen(client_args, stdin=PIPE, stdout=PIPE) as client:
    result = coordinate(server, client)
write_new(Path("PairReport.json"), document(result))
```

Испытательные ключи создаются локально и остаются на своих машинах. Через контроллер передаются запрос на сертификат, открытые сертификаты и технические сообщения. Для расчёта диспетчер обращается по сети к самой службе. После проверки закрываются тестовые процессы и удаляются их временные папки. Контроллер принимает результат только при штатном завершении обеих сторон и сверке первичного и локального заданий. Отдельно запишите, на каких машинах запускались роли и была ли связь прямой. При ошибке сохраняйте диагностические потоки без закрытых ключей. Измерение на одном компьютере не подтверждает связь двух машин.

### Изменённый вариант Fig5

При проверке обновлённого Full добавьте `--transfer` в обе команды стенда и передайте `transfer=True` в `coordinate`. Команда запуска содержит поле `transfer` со значением `files`. В конверте версии 2 пять файлов передаются вместо исходного набора. Привязка сервера к исходной модели сохраняется. Повтор с тем же идентификатором команды и иным способом передачи считается противоречивой командой. При отсутствии поля действует обычный формат версии 1.

Для проверки программ до упаковки используется отдельный сценарий `accept_build_network.py`. Передайте обеим сторонам одинаковую `--version` и абсолютные пути `--portal`, `--dispatcher`, `--compute`, `--console`, `--project`, `--scratch`, `--openssl`. Для библиотек предусмотрен повторяемый аргумент `--lib`. Параметр `--inputs-sha256` каждой стороны задавайте из независимо проверенной описи. Это SHA-256 представления `layout.document` для объекта с полем `binaries` (четыре пары из имени программы в нижнем регистре без префикса NeuroModeler и её SHA-256) и полем `project` (результат `network_inspect.project_id` исходного Fig5). Их нужно сверить до запуска. Вызовите `coordinate(server, client, build_only=True, transfer=True)`. Такие результаты получают отметку `build-test`, и проверка установленного Full их отклоняет.

Для испытания сборки на Windows добавьте `--image` с путём к ранее проверенной описи и `--image-sha256` с её контрольной суммой. В описи в формате JSON для каждого относительного имени указана SHA-256 исходного файла. Программы и папка проекта должны находиться в одном каталоге. Включите в опись только нужные программы, библиотеки, данные портала и проекта, настройки Qt и пояснения к ним. Перед первым запуском стенд переносит только перечисленные файлы в новую временную папку, сверяет каждый файл и заново проверяет четыре программы и исходный Fig5. Журналы консоли и история проекта остаются в этой временной копии до её закрытия.

Участник получает по команде `projectSnapshot` копию исходных файлов завершённого расчёта. Запрос указывает владельца, номер расчёта и контрольную сумму его квитанции. Служба проверяет завершение расчёта, квитанцию и файлы. Сценарий записывает их в новую временную папку, вызывает консоль с параметрами `--check-config copy/project.ini` и сверяет все пять файлов с сервером. Независимый локальный повтор создаётся отдельно из исходной модели при тех же условиях.

### Проект с вложенными папками

Для варианта с `CSNM.Ns=2` добавьте `--nested` к командам обеих сторон. Передача уже включена, дополнительный флаг `--transfer` не требуется. Для Full вызывайте `coordinate(server, client, nested=True)`, для программ до упаковки — `coordinate(server, client, build_only=True, nested=True)`. Для проверки записанных результатов у `validate(info, reports, ...)` те же именованные параметры. Чтобы проверить обратное направление, поменяйте роли машин, укажите на обеих сторонах адрес нового сервера и сохраните отдельный отчёт.

В запросе `projectStart` передаётся `transfer="nested"`. В папке `Data` находятся `Model_00.xml` и `Parameters_00.xml`, в `View` — `Interface.xml`. Файлы `README.md` и `project.ini` остаются в корне. В `project.ini` изменены три относительные ссылки. Контроллер сверяет пять файлов, опись `inputs.json` версии 4 и запись команды `submission.json` с указанием переданного набора.

После получения снимка по квитанции клиент дополнительно выполняет расчёт длительностью 0,4 с из возвращённой копии. В `reports.client.calculation` входят контрольные суммы трёх файлов сигналов, число строк и столбцов, ошибки по столбцам и признак неизменности входов. Для всех 3 200 тактов две метки времени и семь сигналов должны точно воспроизвести двоичный ряд сервера. Независимый повтор из исходной модели остаётся в `reports.client.repeat`. Автономные проверки `test_network_pair.py` используют синтетические записи для этого режима и сами по себе не подтверждают передачу между машинами.

### Совместная проверка на трёх машинах

Для тестовых программ одного снимка используйте [accept_build_network.py](accept_build_network.py) с параметром `--nested`. На каждой машине дополнительно нужны [shared_restart.py](shared_restart.py) и [coordinate_network.py](coordinate_network.py) в каталоге Packaging. Для процесса `serve` передайте `--shared-role server`, а для двух процессов `client` соответственно `--shared-role 151` и `--shared-role 152`. Во всех трёх командах укажите адрес одной испытательной службы. Каждому процессу требуется своя пустая рабочая область.

Вызовите `shared_restart.coordinate(server, first, second)` с тремя объектами Popen в указанном порядке, двоичными каналами stdin и stdout и отдельными журналами stderr. Управляющая программа согласует моменты отправки команд, остановки службы и продолжения расчётов. Передача проектов и сигналов идёт между рабочими местами и службой. Не сохраняйте промежуточный обмен. Для сверки [записанного результата](../Docs/ResearchPortal/SharedRestart.json) выполните из Packaging команду `python -B -m unittest test_network_pair.SharedRestart`.

## EN

For a three-host build trial, add `--nested` and `--shared-role server`, `--shared-role 151` and `--shared-role 152` to the server and two client workers respectively. Pass their binary pipes to `shared_restart.coordinate(server, first, second)`. Keep stderr separate. Both workstations contact Compute directly.

Use `--transfer` on both Full workers and `transfer=True` on the coordinator for the modified Fig5 copy. The separate `accept_build_network.py` worker takes pinned build inputs and requires `build_only=True, transfer=True`. On Windows, pass a trusted file manifest and its SHA-256 using `--image` and `--image-sha256` to prepare a private runtime copy. This trial provides no installer evidence.

Use `--nested` on both workers to transfer the Fig5 project with `CSNM.Ns=2` and relative references to `Data` and `View`. Call `coordinate(server, client, nested=True)` for Full, adding `build_only=True` for prepackaging tests. The same keywords apply to `validate(info, reports, ...)`. The client runs the returned copy for 0.4 s and compares all 3,200 rows and nine columns with the server trace. The report keeps this check in `reports.client.calculation` and the independent local run in `reports.client.repeat`. Use a separate report for each direction.

Use the same reviewed test revision and two separately pinned Full archives of one version. Run the server and client workers on dedicated hosts with a trusted binary control channel, separate stderr and a private scratch directory on each. Pass the same private server address and service port to both workers. The coordinator relays public certificates and control messages. Private keys remain local and the C++ services exchange data directly. Keep the report, host roles and any failed attempts. See [measurements and limitations](../Docs/ResearchPortal/NetworkTrials.md).

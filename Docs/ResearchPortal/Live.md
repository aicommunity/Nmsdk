# Две правки одной ячейки / Two edits of the same field

## RU

[Задание](Designer.md) проверяет, как две правки одного параметра попадают в открытую модель. В этой проверке штатное окно и веб-клиент работают с одной ячейкой в одном процессе. Второй процесс держит другую копию Fig5 с тем же названием. В обоих проектах исходная амплитуда равна 1.

| Действие | Ячейка Проектировщика | Амплитуда в памяти первого процесса | Вторая копия | Исходный файл |
| --- | --- | --- | --- | --- |
| В браузере введено 0,375, в ячейке введено 0,625 | Ввод не завершён | 1 | 1 | 1 |
| В ячейке нажата клавиша Enter | 0,625 | 0,625 | 1 | 1 |
| В браузере нажата кнопка «Обновить» | 0,625 | 0,625 | 1 | 1 |
| В браузере нажата кнопка «Применить» | 0,375 | 0,375 | 1 | 1 |
| Диспетчер перезапущен при открытом окне | Последнее подтверждение было для 0,375 | 0,375 | 1 | 1 |

Пока ввод в ячейке не завершён, [веб-клиент](../../Scripts/ResearchPortal/live_designer.py) проверяет отказ в записи. После нажатия Enter изменяется версия проекта. Старую команду применить нельзя. В браузере исследователь видит одновременно принятое значение 0,625 и свой черновик 0,375. Команда обновления позволяет сравнить их. Команда применения передаёт 0,375 уже для новой версии.

[Проверка Qt](../../Tests/Integration/GUI/DesignerLiveChecks.h) вводит число через штатный редактор и после ответной команды читает значение той же ячейки без принудительного обновления. Проверка не вызывает обработчик команд напрямую. Тестовые файлы в отдельном временном каталоге задают порядок действий двух клиентов. Значения и подтверждения проходят через обычный диспетчер и веб-сервер.

### Как повторить

Соберите Release с тестами, штатной программой, консолью, порталом и диспетчером. Включите `NMSDK_PORTAL_LIVE_QT_TESTS`. Для браузеров укажите в `NMSDK_PORTAL_BROWSER_PYTHON` путь к интерпретатору с Playwright, Chromium и Firefox. Для тестовой сборки окна используйте Ninja с MSVC на Windows или Unix Makefiles на Linux. Запускайте CTest в среде компилятора с доступными библиотеками и модулями Qt.

```sh
cmake -S . -B build -DBUILD_TESTING=ON -DNMSDK_PORTAL_LIVE_QT_TESTS=ON
cmake --build build --config Release --target NeuroModeler NeuroModelerConsole NeuroModelerPortal NeuroModelerDispatcher
ctest --test-dir build -C Release --no-tests=error --output-on-failure -R "^ResearchPortal\.Live\."
```

В начале запуска CTest собирает отдельный файл `GuiLayoutAuditLive01` из объектных файлов Проектировщика с тестовой точкой входа. Для сохранения снимков повторите команду `live_designer.py` из вывода `ctest -V` с дополнительным аргументом `--out` и новым каталогом. В журнале `live.txt` последовательно указаны значения 1, 0,625 и 0,375. Снимки 01, 02 и 03 показывают незавершённый ввод, подтверждение в окне и результат применения в браузере.

[Протокол](LiveChecks.json) относится к версии Nmsdk `82e1d80a34eb7a76b25a63586b907b46409d3c29` и отдельным проверяющим файлам, перечисленным в протоколе. На двух узлах Windows и двух узлах Linux штатное окно Qt и клиент HTTP прошли по 12 проверок. На локальной Windows вместо прямой отправки новой правки использованы Chromium и Firefox. Каждый браузер прошёл 14 проверок. Штатные окна работали в режиме offscreen. На первом узле Windows в первом запуске без системного каталога шрифтов снимки содержали только рамки. После подключения шрифтов в тестовом процессе проверены читаемые значения и отличие двух снимков.

Эта проверка дополняет отдельные испытания [редактора и браузера](DesignerChecks.json). Она не подтверждает сохранение правок на диск, закрытие скрытых окон, управление расчётом и независимую пользовательскую приёмку. Кнопка «Применить» здесь меняет значение в памяти. Для подтверждения записи на диск потребуется проверка содержимого файлов.

## EN

Two processes open separate copies of Fig5. A Qt test delegate and the local client operate on the first generator. The pending native edit blocks a conflicting request. Pressing Enter commits 0.625. Refresh leaves the 0.375 draft intact, explicit application changes the native cell, and restarting the dispatcher keeps the in-memory state. The second model and the files remain unchanged.

Enable `NMSDK_PORTAL_LIVE_QT_TESTS` in a Release build with tests and run the commands above in the compiler environment. The driver is a separate test executable. The HTTP client needs no browser. Configure `NMSDK_PORTAL_BROWSER_PYTHON` for the two browser runs. To capture the native and browser views, repeat the verbose test command with `--out` pointing to a new directory. See the [evidence](LiveChecks.json) for the exact scripts, builds and limits. Automated offscreen runs do not establish user acceptance.

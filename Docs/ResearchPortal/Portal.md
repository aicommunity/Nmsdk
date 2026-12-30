# Локальный разбор Fig5 / Local Fig5 exercise

## RU

В этом упражнении исследователь сопоставляет потенциал двух моделей на одном участке архивной записи. Откройте страницу, прочитайте условия эксперимента и выберите участок от 105 до 200 мс. Переключитесь на крупный план. Поочерёдно найдите вершины сплошной и штриховой кривых. Для точного выбора соседних тактов используйте стрелки на клавиатуре. Сохраните обе отметки и проверьте измерение. Вернитесь к полному интервалу и объясните, почему нельзя заменить эти отметки на максимумы всей записи.

На странице есть отдельное задание на интерпретацию. Порядок выполнения свободный. В разделе «Курс» можно проверить, какие навыки уже подтверждены. Очистка отметок позволяет провести измерение ещё раз. Для удаления результатов обоих заданий нужно подтвердить действие в разделе курса.

### Сборка и запуск

Нужны CMake, компилятор C++17, Qt Core и Network версии 5.15 или 6, zlib с функцией uncompress2 и исходные данные закреплённого подмодуля Bin. Вариант отдельной сборки из корня Nmsdk для Linux с подготовленными зависимостями приведён ниже.

```sh
cmake -S App/ResearchPortal -B ../portal-build -DCMAKE_BUILD_TYPE=Release
cmake --build ../portal-build --config Release --target NeuroModelerPortal
../portal-build/portal/Release/NeuroModelerPortal
```

В настроенной сборке Nmsdk можно собрать ту же цель. В Windows запустите в терминале `..\build\portal\Release\NeuroModelerPortal.exe` из дерева с каталогом сборки `../build`. Нужны библиотеки Qt и zlib, доступные рядом с программой или по PATH. Используйте один комплект Qt. Отдельная сборка не является установщиком.

Перейдите по выведенному адресу, обычно [http://127.0.0.1:18724/](http://127.0.0.1:18724/). Завершите работу сочетанием Ctrl+C в терминале. Если порт занят, задайте другой через `--port 18725`. Для изолированных тестов подходит `--port 0`. У каждого порта своё хранилище браузера. Прогресс хранится на этом компьютере в профиле браузера. При отключённом хранилище результаты сохраняются лишь до закрытия страницы. Проверки пользователя в штатной программе пока нет.

### Устройство и проверка

[Сервер](../../App/ResearchPortal/PortalServer.cpp) на C++ слушает только 127.0.0.1. Из памяти выдаются встроенные HTML, CSS, два сценария и проверенная матрица Fig5. Каталоги файловой системы по сети не открываются. [Читатель](../../App/ResearchPortal/PilotDataReader.cpp) сверяет состав, размер и SHA-256 трёх файлов до начала обслуживания. Распакованный буфер рассчитан на 28 800 чисел. При искажении любого файла сервис не начинает работу. Ключ `--data-dir` позволяет проверить другую копию того же комплекта. Данные Iris2022 проходят проверку целостности, отдельного адреса выдачи для них нет.

Палитра, разделение исходного ряда и видимого интервала, форматирование чисел и личный журнал опираются на [ML Course 0.0.4](https://github.com/aicommunity/mlcourse/tree/0.0.4/mlcourse/ui). Для Fig5 выбирается целый такт без интерполяции. Формула разности времён представлена в HTML, график строится в SVG. Загрузка внешних ресурсов для работы упражнения не требуется. Переход на сайт или к статье по DOI выполняется только по ссылке. Методика [первого эксперимента](https://neuromodeler.ru/index.php?option=com_content&view=article&id=65&lang=ru&Itemid=139) и [разбор восстановления потенциала](https://neuromodeler.ru/index.php?Itemid=676&id=72&lang=ru&option=com_content&view=article) относятся к одной конфигурации.

При подготовке материала применяются [научная сверка](Archives.md), [проверка задания](Fig5Method.md) и проверка готовой страницы в браузере. В сборке Nmsdk для CTest задайте BUILD_TESTING=ON. Дополнительный параметр NMSDK_PORTAL_BROWSER_PYTHON задаёт полный путь к интерпретатору с Playwright и подготовленными Chromium и Firefox. Python нужен только проверкам разработчика.

```sh
cmake --build ../build --config Release --target NeuroModelerPortal PilotDataReaderTests PortalServerTest
ctest --test-dir ../build -C Release -R 'ResearchPortal.(Server|DataReader|Fig5Method|Browser)' --output-on-failure --no-tests=error
python -B Scripts/ResearchPortal/browser_fig5.py --exe ../build/portal/Release/NeuroModelerPortal --browser chromium
python -B Scripts/ResearchPortal/browser_fig5.py --exe ../build/portal/Release/NeuroModelerPortal --browser firefox
```

Браузерные проверки создают временный профиль и запускают только локальный портал. Автоматически отклоняются запросы вне адреса этого процесса. Проверяются клавиатура и указатель, масштабы графика, два неверных и один корректный вывод, одновременный сдвиг отметок, переход в курс и обратно, восстановление после перезагрузки, очистка и независимость нового профиля. Проверяются ширины окна 320, 390, 768, 940, 1280 и 1920 пикселей. Для снимков экрана укажите через `--out` новый каталог вне исходных текстов.

Раздел «Управление» показывает только состояние локального просмотра. В этой версии нет очереди, управления расчётами и обнаружения других экземпляров. На этапе 05 к проверенной странице подключается независимый диспетчер. Испытания с исследователями и оценка методики специалистом ещё предстоят.

---

## EN

Build NeuroModelerPortal from the SDK or the standalone CMake project under App/ResearchPortal. Run it in a terminal and open the printed loopback address. Stop the service with Ctrl+C. The two Fig5 tasks use archived data and store independent credit in the current browser profile and origin. External sources require an explicit link click. No simulation is launched. The C++ reader verifies both pilot archives, while only Fig5 is available to the browser. The optional Playwright tests run in disposable profiles and block external requests. Live control and independent reader evaluation are pending.

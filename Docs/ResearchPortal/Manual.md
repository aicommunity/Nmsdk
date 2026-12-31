# Справка по расчётам / Calculation guide

## RU

В разделе **Справка** можно читать руководство без подключения диспетчера. Начните с задачи. Например, чтобы исследовать влияние задержки стимула на ответ нейрона, введите `PGenerator.Delay`. Из результата поиска откройте «Условия сравнения и серии расчётов» и найдите длительность наблюдения и единицу времени. Перед сравнением максимумов убедитесь, что интервал измерения одинаков для всех запусков. Вернуться к результатам можно по ссылке над оглавлением страницы.

![Содержание русской справки с поиском по параметрам и командам](Images/GuideContents.png)

У каждого подраздела есть адрес. Например, добавьте `#help/portal-runs/schedule` к адресу локального портала для перехода к назначению амплитуды по тактам. Запись об освоении навыка при чтении справки не создаётся.

### Расчёт в окне и в фоне

В меню **Calculate** выделите команду расчёта в окне или фоновой очереди и нажмите **F1**. Выбор команды при этом не выполняется. В открытом диалоге тема зависит от элемента в фокусе. В окне подтверждения **F1** поясняет действие, которое будет выполнено после согласия. Закройте справку. Проверьте проект и идентификатор расчёта, затем подтвердите действие или вернитесь к редактированию.

![Справка к подтверждению запуска, отмены и выхода](Images/GuideConfirm.png)

Пример с четырьмя воздействиями в [описании команд](../../Bin/Help/ru/portal-runs.html) иллюстрирует разницу между журналом и сигналом. Перед тактом 800 две команды устанавливают амплитуду 0,25 и 0,75. Вторая задаёт высоту первого импульса. На такте 801 амплитуда меняется на 0,5. Генератор сохраняет уже начавшийся импульс. Команда с тем же значением на такте 802 остаётся в журнале. Одинаковые ряды сами по себе не подтверждают одинаковую последовательность действий. Сопоставьте их с [журналом воздействий](TickJournal.md) и [проверкой повтора](QueueReplay.md).

### Консоль

Введите `NeuroModelerConsole --help` в установленном окружении. Если рядом с программой есть руководство, перед штатной справкой появляется адрес локального файла. Для перехода к разделу о длительности используйте `--help --calc-time 0.4`. Откройте показанный адрес вручную. При отсутствии страницы сохраняется вывод штатных параметров. В портале ищите ключ целиком, с дефисами. Регистр важен. Ключ `-s` запускает расчёт, а `-S` относится к сохранению проекта.

[Пример для обеих платформ](../../Bin/Help/ru/console.html) использует отдельную копию Fig5. При частоте 8 000 Гц за 0,4 модельной секунды регистрируются 3 200 тактов. Для проверки первого маркера сопоставьте позиции 817 и 820 в двух выходных файлах. Номер такта начинается с нуля. Момент разряда внутри такта уточняют по смещению. Для проверки максимумов потенциала используйте [разбор Fig5](Fig5Pilot.md).

### Обновление и проверка

Исходные страницы находятся в [русском](../../Bin/Help/ru/index.html) и [английском](../../Bin/Help/en/index.html) руководствах. Портал использует русскую редакцию. [Словарь консоли](../../Bin/Help/console-keys.json) указывает разделы для обоих языков. [Словарь элементов окна](../../Tests/Integration/GUI/RunHelpTopics.json) служит независимым образцом для проверки приложения.

Иллюстрации и текст встраиваются в исполняемый файл портала при сборке. Программа на C++ сверяет контрольные суммы иллюстраций при запуске. Для изменения раздела обновите обе редакции, проверьте научные утверждения, затем пересоберите представление страниц. При добавлении страницы явно включите её в список `GROUPS` после проверки материалов. Содержимое папки не импортируется целиком.

```powershell
python -B Scripts/StructuralTraining/check_manual.py
python -B Scripts/ResearchPortal/guide_bundle.py --write
python -B Scripts/ResearchPortal/guide_bundle.py
python -B Scripts/ResearchPortal/test_guide_bundle.py
cmake --build build --config Release --target NeuroModeler NeuroModelerPortal NeuroModelerConsole
ctest --test-dir build -C Release -R '^ResearchPortal[.]Guide[.]' --no-tests=error -V
```

Команды предполагают подготовленную сборку с `NMSDK_PORTAL_LIVE_QT_TESTS=ON`, интерпретатором `NMSDK_PORTAL_BROWSER_PYTHON` с Playwright и установленными Chromium и Firefox. Проверьте присутствие всех тринадцати сценариев — Source, Console, Designer, DesignActions, ComponentActions, WindowActions, NeuronLab, Training, Shared, Diagram, Tools, chromium, firefox. Проверка Designer собирает также вспомогательную программу Qt. Подробности и границы текущего покрытия приведены в [протоколе](ManualEvidence.json). Перенос руководства ещё не означает, что каждая команда, разновидность компонента и каждое его свойство получили проверенное описание.

### Исходная проверка этапа 11.01 в редакции 44860bd083

На рабочей станции Windows первая серия включала 12 проверок сервера и ранее созданных разборов. Из-за порядка определения интерпретатора в CMake в ней отсутствовали сценарии Source и Console. После исправления регистрации отдельно прошли эти сценарии, подготовка вспомогательной программы и Designer. В первом обходе справки в обоих браузерах проверка пустой выдачи ожидала видимого списка без строк. Тест исправлен. Теперь он проверяет текст сообщения о пустом результате и отсутствие ссылок. В итоговой совместной серии прошли 57 из 57 выбранных проверок, включая все пять сценариев справки.

На рабочей станции и двух машинах Linux с Qt 5.15.3 и 6.2.4 проверены 34 страницы, 368 заголовков, 111 различных адресов перехода и 10 изображений в Chromium и Firefox. На Linux портал собран отдельно, в консоли и штатной программе пересобраны изменённые единицы трансляции. В двух языковых версиях штатной программы повторены 12 вызовов F1 и сверены 66 назначений тем на каждую версию. Проверка с модальным подтверждением включает отказ, запуск на паузе, возврат из подтверждения отмены и окончательную отмену на нулевом такте. Использовалась платформа Qt `offscreen`. Работа с реальным оконным менеджером требует отдельной проверки.

Краткая справка Windows показывает 34 обозначения, Linux — 33. Синоним `-?` относится к Windows. Примеры обеих редакций проверены на независимых копиях Fig5. Для Linux и Windows сравниваются число тактов и номера маркеров. Контрольные суммы текстовых файлов сверяются между редакциями внутри одной системы. Различия в окончаниях строк не следует интерпретировать как различия сигналов.

[Отдельные проверки на двух машинах Windows](ManualWindowsEvidence.json) также относятся к редакции `44860bd083` с 368 заголовками. Для обеих машин проверили один и тот же архив. Из 3 410 исходных файлов 1 993 совпали с Git побайтно и 1 417 после приведения окончаний строк. Сборка без каталога Git показывает служебную версию `0.0.0.0`. Для идентификации в протокол записаны ревизия и контрольные суммы файлов. Повторно использовались проверенные статические библиотеки. Сетевая опция отключена. Консоль и F1 прошли проверку на обеих машинах. На W08 проверен также Chromium. На W15 Playwright отсутствовал. При первой попытке скопировать консоль на W08 связывание программы ещё не завершилось. Тест выполнен после готовности файла.

### Команды Проектировщика и панель каналов

В [меню Проектировщика](../../Bin/Help/ru/designer.html) выделите команду и нажмите F1. Чтобы узнать, что сохранится в копии, до выполнения команды прочтите раздел о копировании. В [панели каналов](../../Bin/Help/ru/channels-widget.html) установите фокус на кнопку либо раскройте меню скрытых кнопок и выделите команду. Через F1 можно проверить, к каким каналам относится действие. При отсоединении панели её теперь можно растянуть. При возврате в окно восстанавливается прежнее ограничение ширины.

[Проверка команд](DesignActionsEvidence.json) охватила 38 доступных команд меню и семь кнопок панели в двух формах. Из 70 действий основной формы 15 не размещены, 13 скрыты и четыре остаются недоступными в проверяемом состоянии. Команда копирования пути проверена после открытия проекта. Динамические команды других окон в эти числа не входят.

В первой серии проверка не нашла кнопку клонирования. Отсоединённая панель при рекомендуемой ширине 699 пикселей сохраняла ограничение в 200 пикселей. После исправления проверены и широкая панель, и меню скрытых кнопок. На рабочей станции Windows и на двух машинах Linux в каждом языке получено 49 адресов через F1, включая панель, вложенный редактор и оглавление. В каждом протоколе 377 успешных проверок. Ни одна из 45 команд не выполнилась. Использовалась платформа Qt `offscreen`.

В этой редакции на всех трёх машинах Chromium и Firefox проверили 34 страницы с 364 заголовками, 113 адресами перехода и 10 изображениями. В двух языковых версиях совпадает 101 явно заданный якорь. Повторявшиеся инструкции о каналах объединены. На рабочей станции прошли 15 выбранных проверок, включая шесть сценариев справки и 319 тестов Python. Отчёты W08 и W15 выше относятся к предыдущей редакции.

### Нейронные эксперименты

В [лаборатории](../../Bin/Help/ru/neuron-lab.html) откройте Fig5. Задайте темп 0,01× и сделайте один шаг. Когда расчёт перейдёт на паузу, выделите в меню «До…» команду «Фронт входа» и нажмите F1. Прочтите, как определяется событие. После закрытия справки должен по-прежнему отображаться один отсчёт. Чтобы продолжить расчёт до выбранного события, откройте меню ещё раз и выполните команду. При наличии записи в меню «Дорожки» прочтите раздел о настройке канала. Выбор подписи единицы измерения не изменяет числовой ряд.

В [справке о серии](../../Bin/Help/ru/neuron-lab.html#series) сохранён пример с тремя значениями `PGenerator.Delay`. Через F1 из поля значений X откроется [план серии](../../Bin/Help/ru/neuron-lab.html#series-plan). При одинаковой длине списков X и Y сравните число расчётов для всех сочетаний и для согласованных пар. Укажите, при каких условиях каждый результат допускает сравнение с исходной записью.

[Словарь](../../Tests/Integration/GUI/LabHelpTopics.json) связывает 91 команду, объявленную в исходниках лаборатории, и одну команду передачи копии из Проектировщика с разделами руководства. Из 114 команд окна ещё 23 создаются в общих частях интерфейса. Они проверяются отдельно. Автоматическая сверка исходников обеих локализаций сопоставила 24 именованных раздела и отклонила девять замен адреса другим существующим адресом.

[Протокол живой проверки](LabHelpEvidence.json) охватывает подмножество переходов. Для каждой локализации проверены 14 нажатий F1, из них пять в меню. В число проверок входят повторная сборка меню дорожек, модальное окно настройки канала, смена языка и возврат к тому же разделу. Вызов справки на паузе не изменил процесс, состояние и первый отсчёт в файле. Во время расчёта F1 на кнопке «Пауза» оставила расчёт работающим. Явные нажатия «Пауза» и «Стоп» сохранили одну неполную запись. Число полученных тактов зависит от скорости машины. Проверка не требует строго одинаковой длительности такой записи.

Первая проверка на Windows ожидала фокус во вложенном поле ввода единицы. В этой форме Qt передаёт фокус редактируемому списку. Проверяем фокус на списке или его дочернем элементе и отправляем F1 фактическому получателю. В отдельном запуске из командной строки недоставало пути к модулю Qt `offscreen`. После указания пути из сборки прошли все сценарии. В общей серии на рабочей станции успешно выполнены 24 проверки с 323 тестами Python, включая повтор Fig5 и управление из браузера.

На рабочей станции Windows и двух машинах Linux с Qt 5.15.3 и 6.2.4 получено по 130 подтверждений на локализацию. В Chromium и Firefox проверены 34 страницы с 384 заголовками, 122 адресами перехода и 10 изображениями. В каждой языковой версии штатной справки 124 именованных якоря. Проверка работы с реальным оконным менеджером в эти результаты не входит.

### Структурное обучение

В [каталоге](../../Bin/Help/ru/training.html#catalog) выберите пример Iris. На панели управления задайте протокол «Один паттерн» и выделите первую строку с идентификатором 22. Установите фокус на кнопку «Итерация» и нажмите F1. Закройте справку. После явного нажатия кнопки дождитесь паузы и откройте [справку об управлении](../../Bin/Help/ru/training-controls.html#keys) ещё раз. Одна итерация может включать много тактов. Для сравнения двух запусков запишите отдельно число итераций и прошедшее модельное время.

В редакторе отметьте две первые строки и выберите [совпадающие импульсы](../../Bin/Help/ru/training-data.html#spikes) калибровочного входа. Выделите в меню второй импульс и нажмите F1. После возврата сравните номер выбранной строки, вход и задержку с исходными значениями. Чтобы изменить выбор, повторно откройте меню и выполните команду.

[Словарь](../../Tests/Integration/GUI/TrainingHelpTopics.json) связывает 78 команд из шести исходных файлов с разделами руководства. Ещё 25 из 103 команд относятся к общим окнам. Проверка сопоставила адреса с действующим перечнем элементов и отклонила 20 замен на другие существующие адреса. Уточнены шесть страниц в каждой локализации.

В [проверке на шаблоне Learner](TrainingHelpEvidence.json) F1 не вызвала создание проекта, сохранение, обучение, выбор другого импульса, продолжение или остановку. После явного запуска итерации проверили модельное время, структуру и сохранение паузы. Только явная остановка завершила работу. Шесть файлов исходного проекта остались неизменными. Архив не создавался. Здесь проверяется работа интерфейса. Для исторического эксперимента с другой последовательностью предъявлений см. [разбор Iris2022](IrisPilot.md).

В первом запуске Windows после закрытия модального редактора проверка не обнаружила фокус на кнопке обучения. В тесте явно активировали основное окно и проверили возврат фокуса. Во время проверки обнаружена также ошибка обозначения единицы в тестовом протоколе. Значение `StructuralTrainingSession::modelTick()` поступает через `MModel_GetTime` из [счётчика времени](../../Rdk/Core/Engine/UTime.h) в микросекундах. Первая итерация на этой копии завершилась при 667 000 мкс, то есть 667 мс. Теперь в протоколе записывается `MODEL_US`, а в файле результатов — `model_time_us`. На Linux отдельно пересобрали проверочную программу и повторили сценарий на тех же сборках. На машине с Qt 6.2.4 в первой серии протокол уже содержал отметку об успешных проверках, но процесс не завершился за 165 с. Этот запуск не засчитан. Точная причина ожидания в нём не установлена. Повторный запуск, который зависел от получения его полного отчёта, не начался. В окончательной проверке закрываем штатное окно, в первый раз отменяем закрытие и проверяем доступность проекта, во второй раз явно отказываемся от сохранения временной копии. Проверяем ответ в каждом диалоге и успешное завершение процесса. В счётчике решений разделены увеличение и чтение значения, чтобы нумерация не зависела от порядка вычисления аргументов.

В отдельном каталоге повторной сборки Linux был скопирован исполняемый файл портала без папки `data`. В обоих браузерах служба не запустилась. После копирования каталога из той же сборки проверены контрольные суммы `Fig5.dat`, `Fig5.json` и `Iris2022.json`. Обе проверки браузеров выполнены повторно. В протоколе сохранены начальные ошибки и результаты повторов.

Для каждой локализации на рабочей станции Windows и двух машинах Linux подтверждены 15 переходов по F1, из них четыре из меню. В каждом протоколе по 136 успешных проверок. Использовалась платформа Qt `offscreen`. На рабочей станции прошли 19 выбранных проверок с 328 тестами Python, в том числе проверка архива и выхода. На каждой машине Chromium и Firefox проверили 34 страницы, 384 заголовка, 123 адреса перехода и 10 изображений.

### Общие элементы трёх окон

В окне выбора режима, каталоге и диалоге сравнения выделите интересующую команду и нажмите F1. Окно справки учитывает, из какого режима поступил запрос. Например, кнопка «Домой» в самой справке открывает начальную страницу, а F1 на этой кнопке объясняет навигацию в текущем режиме. Для возврата к предыдущему разделу используйте историю. При чтении текста повторное нажатие F1 сохраняет текущий раздел.

В [таблице соответствий](../../Tests/Integration/GUI/SharedHelpTopics.json) описано 25 мест создания элементов. С учётом повторного использования зарегистрированы 18 обращений из Проектировщика, 23 из нейронных экспериментов и 25 из структурного обучения. Число привязок не равно числу отдельных команд.

В [протоколе](SharedHelpEvidence.json) разделены проверки общих элементов и всей программы. На рабочей станции Windows и двух машинах Linux общие элементы Qt проверялись в небольших тестовых окнах с контрольным каталогом. В каждой локализации проверены 138 нажатий F1, в том числе повторных, шесть модальных диалогов и 12 открытий рисунков. Chromium и Firefox проверили 384 заголовка и 123 адреса перехода. На рабочей станции также прошли все 23 выбранных сценария, включая работу с тремя основными окнами. В эту серию вошли 333 теста Python.

### Схема и описание проекта

В [схеме](../../Bin/Help/ru/modern-diagram.html) раскройте дерево портов и выберите строку. Нажмите F1. Откроется пояснение к выбору порта. Строка останется выделенной. Если перевести фокус на холст, F1 покажет управление видом. Миниатюра схемы использует ту же сцену. При поиске получателя нажатия учитывается только основное интерактивное представление. В [описании проекта](../../Bin/Help/ru/designer.html#description) разъяснены просмотр черновика и сохранение файла отдельно от модели.

[Таблица соответствий](../../Tests/Integration/GUI/DiagramHelpTopics.json) связывает 33 команды схемы и пять команд описания проекта с разделами справки. Для каждой привязки проверяется реакция на подмену адреса. Ещё два теста различают завершение переключения и завершение создания связи в русской и английской редакциях.

[Протокол](DiagramHelpEvidence.json) охватывает рабочую станцию Windows и две машины Linux. В первой передаче на Linux отсутствовало семь файлов предыдущего изменения. Сборка остановилась из-за прежнего объявления конструктора окна справки. После сверки с перечнем предыдущей поставки переданы 445 файлов. На каждой машине Linux в составе программы заново скомпилированы 39 единиц, использованы 112 неизменённых объектных файлов. Дополнительно собрана проверка схемы. Портал собран отдельно.

В каждой локализации проверены 27 нажатий F1 на штатном виджете схемы с контрольным узлом без расчёта. Из 24 команд меню были доступны 17. Для остальных семи проверена привязка. Тест не проверял запись описания, переходы между документами в Qt WebEngine, системный захват клавиатуры и вывод окна поверх других окон рабочего стола. Chromium и Firefox проверили 384 заголовка и 126 адресов перехода.

### Окна Проектировщика

Выделите пункт **Window → Workspace layout → Monitoring** и нажмите F1. Здесь сохраняют и возвращают [расположение панелей](../../Bin/Help/ru/designer.html#preset). Одноимённая настройка в меню **View** изменяет плотность графика. Если основное окно скрыто, выделите на отдельной панели **Window → Layout → Show Workspace** и нажмите F1. Справка откроется у панели, рабочее окно останется скрытым.

У формы компонента появилась возможность открыть [меню размещения](../../Bin/Help/ru/designer.html#hosts) правой кнопкой мыши на краю панели быстрых команд. Этот путь доступен и в закреплённой, и в отделённой форме. Для перемещения выберите команду явно. Тест использует зарегистрированную только на время проверки форму, меню пользовательского расширения и изолированную копию Fig5.

[Карта команд](../../Tests/Integration/GUI/WindowHelpTopics.json) содержит 26 записей. Две из них описывают применение и сохранение каждого из трёх расположений. Ещё два повторных вызова проверяют разные окна одной команды. Всего проверены 32 нажатия F1 и три снимка на язык. Программа отделяет и возвращает форму только после явных действий. В конце сценария амплитуда равна исходной единице, у модели один канал, несохранённых изменений и запусков нет.

[Протокол](WindowHelpEvidence.json) сохраняет и предварительные прогоны на рабочей станции. При первом запуске из оболочки отсутствовал полный путь к библиотекам. Затем пришлось различить два пункта Monitoring по родительскому меню, заполнить историю в действующем изолированном профиле и дождаться активации отдельного окна перед следующим вызовом меню. В итоговых проверках на Windows и двух машинах Linux выполнено по 220 проверок на язык. В каждом браузере проверены 388 заголовков и 128 адресов перехода. Проверки Qt выполнялись без вывода окон на рабочий стол. Сохранение пользовательских расположений и перестановка реальных окон средствами операционной системы в этот тест не входят.

### Проверка реестра команд

Сравниваем тройки из окна, файла и устойчивого ключа команды. Это позволяет заметить замену одного действия другим даже при неизменном количестве строк. Одно место создания элемента может использоваться в нескольких окнах. Из 367 мест получено 408 строк. На один элемент формы приходится одна строка в каждом применимом окне, даже если на разных этапах работы приложение заново создаёт его много раз.

| Окно | Связь со справкой | Недоступно | Всего |
|---|---:|---:|---:|
| Проектировщик | 159 | 32 | 191 |
| Нейронные эксперименты | 114 | 0 | 114 |
| Структурное обучение | 103 | 0 | 103 |
| Итого | 376 | 32 | 408 |

[Сводная проверка](CommandHelpEvidence.json) сопоставляет действия с семью таблицами и обеими языковыми версиями руководства. Из 66 элементов диалогов расчёта 31 отнесён к командам, остальные 35 полей проверяются отдельно. Связь с разделом справки не доказывает, что действие выполнено в каждой сборке и на каждом этапе эксперимента. Для детальной сверки укажите новый каталог вывода.

```powershell
python -B Scripts/ResearchPortal/test_command_coverage.py --out ../CommandCoverage01
python -B Scripts/ResearchPortal/test_form_declarations.py -v
```

В файлах `commands.csv` и `excluded.csv` появятся положения в исходном коде и результаты проверки. В `coverage.json` дополнительно указаны условия сборки, поля диалогов и пояснения к недоступным пунктам. Этот рабочий отчёт не входит в поставку.

В [исходной проверке формы](FormDeclarationEvidence.json) исследованы 70 объявлений. Из 32 исключений 15 не добавлены на панель или в меню, 13 скрыты и четыре выключены, включая три команды отключённого подменю. На изолированной форме Qt 5.15.2 проверены четыре состояния в трёх стилях. В стилях Windows и windowsvista можно выделить недоступные **Application Options** и **Broadcasters**. В Fusion при движении стрелкой эти строки пропускаются.

В полной программе с контрольным проектом Fig5 сначала проверена недоступность обеих команд. Затем для двух меню задан стиль Windows. Для каждого языка зарегистрирован 51 переход по F1, включая два пояснения [недоступности](../../Bin/Help/ru/designer.html#availability). Оба пункта остались отключены. Исправлены инструкции по доступу к [связям компонента](../../Bin/Help/ru/component-links-widget.html) и [настройкам TCP-сервера](../../Bin/Help/ru/tcp-server-widget.html).

Здесь зафиксирована граница исходного реестра. Действия дополнительных окон редактора, профилирования, просмотра сигналов и изображений требуют отдельной проверки.

### Справочник компонентов и свойств

В Проектировщике выберите компонент и нажмите **F1** в дереве компонентов. Откроется описание типа. В таблице свойств эта же клавиша ведёт к описанию выделенной строки. Для поиска можно нажать кнопку **F1** на панели инспектора и ввести, например, `PulseLibrary NArticleNeuron Gain`. В английском интерфейсе названия элементов управления переведены, текст справочника остаётся русским.

Уже при вводе нового значения клавиша **F1** показывает краткую подсказку у поля. Окно справочника при этом не открывается. Если нажать **Esc**, введённое значение отменится. В первой реализации открытие окна приводило к потере фокуса и записи черновика в модель. В [контрольном эксперименте](ComponentHelpEvidence.json) с Fig5 ввели `0.625` для `PGenerator.Amplitude`. После вызова справки курсор оставался в редакторе, в модели сохранилось исходное значение `1`. При отмене проект остался без изменений.

В модели `PGenerator` и `CSNM` обозначают экземпляры. В справочнике ищем зарегистрированные типы `NPGenerator` и `NArticleNeuron` с указанием библиотеки. Если известен только код свойства, возможны ошибки в единицах измерения. Так, интервал `TimeInterval` измеряется в секундах у `BasicLib / UStatisticDoubleMatrix` и в миллисекундах у `CvBasicLib / BStatisticSimple`. При отсутствии точного соответствия выводится предупреждение.

[Справочник](../../Bin/Help/ru/components/ComponentGuide.json) содержит 325 регистраций в четырёх библиотеках. Им соответствуют 166 реализаций на C++ и 36 семейств. Для трёх регистраций файловых источников в проверенной версии предусмотрена только Windows. Присутствие компонента в конкретной сборке проверяют отдельно. В [словаре свойств](../../Bin/Help/ru/components/properties.json) 9 680 привязок. Из них 668 описаны для конкретного типа, 6 087 для семейства и 2 925 относятся к общим унаследованным свойствам.

```powershell
python -B Scripts/ResearchPortal/test_component_guide.py -v
```

Проверка сопоставляет регистрации в исходном коде и адреса свойств, проверяет единицы и ограничения на выбранных примерах. В двух вариантах записи каждого проекта сопоставлены 56 назначений параметров Fig5 и 36 назначений Iris2022. Из них получено 78 различных описанных пар типа и свойства. Дополнительно в проектах встречается служебный параметр `MemoryMonitor` у `Model`, `Recorder` и `Subject`. При задании неверной библиотеки и при отсутствии файла словаря проверяется отказ от подстановки. Живая проверка в штатном окне охватывает пять примеров, включая `NNeuronLearner.HistoricalCompatibility`. Смысл остальных описаний требует предметной оценки.

### Поиск компонентов в браузере

В разделе **Справка** откройте **Справочник компонентов и свойств**. Если в обычном поиске уже задан запрос, выберите **Искать в компонентах и свойствах**. По ссылке из статьи о редакторе свойств можно сразу открыть список. Словари загружаются с локального сервера при первом переходе к справочнику.

Рассмотрим задержку начала импульса. Введите `PGenerator.Delay`, в карточке `NPGenerator` выберите `Delay`. Откроется определение задержки в секундах. Вернуться к результатам можно клавишами навигации браузера. Поиск `NArticleNeuron.Mode` даёт четыре варианта регистрации одного класса. Перед переносом значения в модель сопоставьте библиотеку и зарегистрированное имя. Для отдельного свойства можно сохранить адрес вида `#components/PulseLibrary/NPGenerator/Delay`.

Фильтры позволяют выбрать платформу, библиотеку и группу компонентов. Например, в исходном коде для Linux предусмотрены 322 регистрации, для Windows 325. Если указать `BasicLib`, записи `CvBasicLib` из результатов исключаются. Поиск и просмотр не запускают расчёт и не изменяют учебный прогресс.

[Проверка в браузерах](ComponentWebEvidence.json) сопоставляет текст 325 карточек и 9 680 описаний свойств с двумя словарями. Для каждой привязки проверяются адрес, назначение, единица, ограничения и область применимости. Проверяются также навигация с клавиатуры, возврат к выборке, ширина 320 пикселей и отказ при подмене каждого словаря. Автоматическая сверка подтверждает соответствие выбранной редакции. Научную оценку текста проводят отдельно.

```powershell
ctest --test-dir build -C Release --no-tests=error -R "^ResearchPortal[.](Guide|Components)[.](chromium|firefox)$" --output-on-failure
```

[Отдельная проверка в Windows](ComponentWindowsEvidence.json) относится к редакции `313b5fabdb`. Для W08 и W15 взяты одни и те же 3427 файлов, сверенные с Git. У 1463 различались только окончания строк. Обе сборки выполнены заново с Qt 5.15.2 без сетевой опции и без каталога Git. Поэтому в них записана версия 0.0.0.0. В каждой локализации проверены 39 условий для свойств, 390 для команд Проектировщика, 220 для окон и 158 для диалогов расчёта. В отдельной программе проверено 27 обращений к справке схемы. Консольный пример Fig5 дал одинаковые выходные файлы на обеих машинах. На W08 также пройдено руководство в Chromium. Эти проверки предшествуют добавлению веб-справочника и расширению контекстной справки инспектора.

### Инспектор и дополнительные окна

В инспекторе свойств учитывайте, где находится указатель ввода. В строке параметра **F1** показывает описание свойства, а в открытом контекстном меню объясняет выделенную команду. Если снять выделение, открывается общее [описание редактора](../../Bin/Help/ru/component-property-editor.html). Чтобы изменить значение, выберите строку и нажмите **F2**. В многострочном редакторе **Ctrl+Return** передаёт текст на проверку. После правки перечитайте значение в модели. Для сохранения в файлах проекта требуется отдельная команда.

В [списке компонентов](../../Bin/Help/ru/components-list-widget.html) различаются действия с узлом и его свойствами. Для редактора и двух вариантов списка сверены 41 команда с переходом к статье и кнопка справочника. Ещё две команды выключены, 38 объявлений не размещены. Эти числа относятся к дополнительным окнам. При подсчёте покрытия исходного реестра 408 их учитывают отдельно.

| Рабочее окно | Что проверить |
|---|---|
| [Список классов](../../Bin/Help/ru/classes-list-widget.html) | Имя регистрации, группировка, выбранная библиотека и наличие связи с классической схемой при создании класса |
| [Мастер конфигурации](../../Bin/Help/ru/configuration-wizard.html#step) | В поля Global и Default вводится частота в герцах. Максимальное модельное время задаётся в секундах, минимальный межшаговый интервал в миллисекундах |
| [Окно изображений](../../Bin/Help/ru/images-widget.html) | Источник и канал выбранной ячейки. После её удаления повторите выбор |
| [Профилирование](../../Bin/Help/ru/profiling-widget.html#read) | Длительность вычисления и интервал между вызовами. Для компонентов средний интервал приведён в седьмом столбце |
| [Наблюдения](../../Bin/Help/ru/watch-window.html) и [график](../../Bin/Help/ru/graph-widget.html) | Адрес источника, ось времени, масштаб, способ сохранения и состав панели |

В старой версии мастера над полями частоты было указано время в миллисекундах. Сопоставим введённое целое значение с ходом модельного времени. Номинальный период в секундах равен обратной величине частоты. Например, при 8 000 Гц в Fig5 он составляет 125 мкс. При частотах, для которых деление миллиона на частоту даёт остаток, фактическое накопление времени зависит от режима учёта долей микросекунды. Подписи исправлены без изменения настроек проектов и алгоритма расчёта.

[Панель состояния](../../Bin/Help/ru/status-panel.html#autosave) позволяет выбрать сохранение проекта при закрытии. Изменение самой настройки может потребовать записи конфигурации. [Журнал](../../Bin/Help/ru/logger-widget.html#export) выгружает текст после фильтрации. На [схеме](../../Bin/Help/ru/draw-engine-widget.html) показано, как проверить получателей сигнала на примере Fig5.

[Проверки дополнительных окон](ToolsHelpEvidence.json) охватывают 243 назначения тем в 12 файлах. Одна тема может относиться к группе полей. В отдельном запуске Qt без проекта проверяются подсказки, отмена диалогов, отсутствие изменений в реестре классов и освобождение временных меню графика. В загруженном Fig5 проверяются меню свойств и окно XML. Изменение библиотек, подключение оборудования, измерение производительности реального расчёта и работа с физической клавиатурой требуют отдельных проверок.

## EN

Open **Справка** in the local portal to search the Russian guide. The native manuals are available in [English](../../Bin/Help/en/index.html) and Russian. On the Calculate menu select a Fig5 action and press F1 without activating it. The [run guide](../../Bin/Help/en/portal-runs.html) explains confirmation, scheduled changes, recovery and replay. The [console guide](../../Bin/Help/en/console.html) includes Windows and Linux examples. Preserve case when looking up switches.

Run the commands above after reviewing both editions. The portable web guide is embedded in the C++ executable. Rebuilding the reviewed data requires Python. Reading it does not. The [verification record](ManualEvidence.json) distinguishes address checks from live interactions. All 57 selected regression cases passed on the Windows workstation. Two Linux builds also passed the console examples, offscreen dialogs and Chromium and Firefox checks. Windows lists the additional alias `-?`. [Additional Windows builds](ManualWindowsEvidence.json) cover revision `44860bd083` on W08 and W15. Both passed console and dialog checks. W08 also ran Chromium. The Git-free build used a placeholder version and was identified by file digests. Coverage of the complete command and component inventories is still in progress.

### Designer actions and channel toolbar

Highlight a [Designer command](../../Bin/Help/en/designer.html), focus a [channel button](../../Bin/Help/en/channels-widget.html) or select a hidden button in the overflow menu. Press F1 to read its topic before changing the project. Detaching the panel now allows it to expand beyond its docked limit.

The [action checks](DesignActionsEvidence.json) verified 38 available commands and seven buttons without triggering them. Each offscreen session on the workstation and two Linux hosts checked 49 destinations in each language, including the compact menu. Other windows and actions unavailable in this state require separate checks. Both browsers read the updated 34 pages with 364 headings and 113 destinations. All 15 selected workstation checks passed.

### Neuron experiments

Open Fig5 in [Neuron Experiments](../../Bin/Help/en/neuron-lab.html). Step once, select the input edge command in the event menu and press F1. Closing help should leave the run paused at one sample. Open the menu again to execute the command. The [series example](../../Bin/Help/en/neuron-lab.html#series) and [plan](../../Bin/Help/en/neuron-lab.html#series-plan) explain how to choose comparable measurements.

The [source map](../../Tests/Integration/GUI/LabHelpTopics.json) covers 91 laboratory commands and one Designer command. Shared controls are tracked separately. The [offscreen checks](LabHelpEvidence.json) exercised 14 F1 requests per language on the workstation and two Linux hosts, including the channel dialog, rebuilt menus, a paused process and a running process. Only explicit commands stopped the run. Both browsers checked 384 headings and 122 destinations. All 24 selected workstation checks passed.

### Structural training

Select Iris pattern 22 and the single pattern protocol. Use F1 on the iteration control before running it and after it pauses. The [training chapter](../../Bin/Help/en/training-controls.html#keys) distinguishes one iteration from a model step. The first iteration in this Learner fixture reached 667 ms. The corrected test records model time in microseconds.

The [source map](../../Tests/Integration/GUI/TrainingHelpTopics.json) covers 78 commands. The [offscreen checks](TrainingHelpEvidence.json) cover 15 F1 requests per language, including coincident calibration spikes, the modal editor and a paused training session. The first Qt 6 run timed out during exit. The final test cancels the first close request and explicitly discards the private draft on the second request. Both hosts repeated the checks with the corrected time field. The first browser attempt in the separate Linux runtime lacked the pilot data directory. Both browsers passed after the three files were restored and verified. All 19 selected Windows workstation checks passed. The [historical study](IrisPilot.md) has its own protocol and evidence.

### Shared controls

Press F1 on a mode selector, catalogue command or comparison control. Help uses the calling window to select the topic. F1 on the Home button explains navigation, while pressing Home opens the starting page. F1 in the text preserves the current section.

The [mapping](../../Tests/Integration/GUI/SharedHelpTopics.json) counts 66 bindings across three windows for 25 creation sites. The [checks](SharedHelpEvidence.json) used small Qt hosts with actual controls and a test catalogue. Each language on Windows and both Linux machines covered 138 F1 requests including repeats, six modal dialogs and 12 figure openings. Chromium and Firefox checked 384 headings and 123 destinations. The separate workstation regression suite passed all 23 selected scenarios including the three application windows and 333 Python tests.

### Diagram and project description

Select a port in the [diagram](../../Bin/Help/en/modern-diagram.html) and press F1. Help explains the port selection without activating it. Move focus to the canvas to read about the view. The [project description](../../Bin/Help/en/designer.html#description) explains how to preview a draft and save it separately from the model.

The [mapping](../../Tests/Integration/GUI/DiagramHelpTopics.json) covers 33 diagram commands and five description commands. The [results](DiagramHelpEvidence.json) include a corrected Linux export after the first compile encountered an old constructor declaration. Both Linux hosts rebuilt 39 translation units, reusing 112 unmodified objects. On Windows and both Linux machines the actual diagram widget with a sample node passed 27 F1 checks per language, including the 17 active menu entries. The seven inactive entries had binding checks only. This test did not edit a project description, exercise WebEngine history, check desktop stacking or run a calculation. Chromium and Firefox checked 384 headings and 126 destinations.

### Designer windows

Highlight **Window → Workspace layout → Monitoring** and press F1. It explains [workspace layouts](../../Bin/Help/en/designer.html#preset). The Monitoring option under View concerns plot density. Open the placement menu by right-clicking the edge of a component form's [quick controls](../../Bin/Help/en/designer.html#hosts). F1 on Attach to MDI keeps a detached form floating.

The [26 entries](../../Tests/Integration/GUI/WindowHelpTopics.json) include two commands shared across three named layouts. The [checks](WindowHelpEvidence.json) covered 32 visits and 220 assertions per language on Windows and both Linux machines, using a private Fig5 project and a test form. Explicit commands detached and reattached it. The model remained unchanged. Earlier trials document the runtime path, duplicate labels, initial history and window activation. Chromium and Firefox checked 388 headings and 128 destinations. This offscreen test did not save user layouts or verify desktop window stacking.

### Command inventory

Run the two commands in the Russian section with a fresh output directory to export the detailed mappings. The [coverage record](CommandHelpEvidence.json) distinguishes 367 source sites from 408 window-specific entries. The guide covers 159 Designer commands, 114 in Neuron Experiments and 103 in Structural Training. Another 35 fields in the calculation dialogs are checked separately.

The [form review](FormDeclarationEvidence.json) found 15 unplaced, 13 hidden and four disabled actions. Three styles and four states were tested on the generated Qt form. In the full offscreen application, two menus were also tested with the Windows style. F1 explained Application Options and Broadcasters without enabling them. Each language recorded 51 visits. The manual corrects access to [component links](../../Bin/Help/en/component-links-widget.html) and the [TCP server settings](../../Bin/Help/en/tcp-server-widget.html). Coverage of the original inventory does not include every auxiliary editor and display action.

### Component and property reference

Press **F1** in the component tree for a registered type or on a selected property for its definition. Use the inspector toolbar button to search by library, registered type and field. Descriptions are in Russian. During input, F1 shows a preview next to the field and retains the draft. Esc discards it. See the [regression record](ComponentHelpEvidence.json) for the initial unintended edit and the corrected Fig5 check.

The catalogue contains 325 registrations in four libraries, representing 166 implementations. Of 9,680 bindings, 668 have type-specific text, 6,087 use family descriptions and 2,925 share inherited definitions. Registration depends on the platform and installed build. The five live cases cover two Fig5 instances, the different time units of two properties named `TimeInterval` and the Iris2022 compatibility setting. The source checks above cannot establish every definition or availability on every machine. Full expert review is pending.

### Browser reference

Open **Справка → Справочник компонентов и свойств** to load the two local dictionaries. Search for `PGenerator.Delay` and select `Delay`, or open `#components/PulseLibrary/NPGenerator/Delay`. Compare the four registrations found by `NArticleNeuron.Mode` before applying a setting. Filter by platform, library or family. A library name such as `BasicLib` excludes `CvBasicLib`. The [browser checks](ComponentWebEvidence.json) verify all definitions against the reviewed edition on Windows and Linux, including invalid addresses and rejection of changed copies. Browsing leaves calculations and course progress unchanged.

[Two independent Windows builds](ComponentWindowsEvidence.json) cover revision `313b5fabdb`. The builds used the same 3,427 source files, Qt 5.15.2, no network option and no Git metadata. The reported version is therefore 0.0.0.0. Both machines passed the offscreen Designer, window, property, diagram and dialog checks in both languages and produced identical Fig5 output files. W08 also passed the Chromium manual test. These results predate the browser component catalogue and subsequent inspector changes.

### Property editor and auxiliary windows

Use F1 on a selected row to look up its definition. In the context menu, F1 explains the highlighted action and leaves it unexecuted. In the configuration wizard, Global and Default are frequencies in hertz. At 8,000 Hz the Fig5 period is 125 microseconds. The model time limit uses seconds and the minimum interval uses milliseconds. The status panel setting saves the project on close. Log export respects the active filters.

[Checks for the additional windows](ToolsHelpEvidence.json) distinguish declared bindings from live visits. The separate Qt application uses an empty profile, no project, and the Modern wizard style offscreen. The Designer test with Fig5 covers editor menus and XML. Neither test represents an independent user trial or a successful write to a class library.

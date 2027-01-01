# От публикации к собственному эксперименту

## RU

Начните с исследовательского вопроса в «Публикациях». В карточке 28.01 откройте упражнение Fig5, в карточке 30.01 — Iris2022. Оба упражнения используют сохранённые результаты. Можно изучить графики и проверить вывод без запуска расчёта. Результаты архивного задания сохраняются отдельно от расчётов.

### Где открыть свой результат

Для работы с очередью добавьте компонент «Управление расчётами» и при запуске выберите «Открыть портал с локальным практикумом». Если портал открыт для чтения, упражнение подскажет, как перейти в практикум.

* **Fig5.** Под архивным графиком и на странице сигналов есть ссылка «Результаты и запуск Fig5». Она открывает очередь. Найдите завершённый расчёт и выберите «Открыть результат». Для сопоставления с архивом выберите исходный профиль без дополнительных воздействий. Для нового эксперимента следуйте [инструкции к диспетчеру](Dispatcher.md).
* **Iris2022.** Раскройте «Последняя серия Iris2022 и условия нового запуска». Диспетчер показывает состояние последней серии. После завершения сверьте идентификатор, квитанцию и различия по 14 этапам. Чтобы обучить нейрон заново, нажмите «Новая серия…» и подтвердите действие. Расчёт может занять несколько часов. Для работы в Проектировщике откройте отдельную инструкцию «Как обучить нейрон на № 51 и № 61 в штатной программе».

В [первоначальном практикуме](IrisPractice.md) раздел со сведениями о последней серии назывался «Повторить обучение на № 51 и № 61». В новой редакции разделы для Проектировщика и для диспетчера разделены.

### Как проверены переходы

[Браузерная проверка](../../Scripts/ResearchPortal/check_article_routes.mjs) открывает карточки, переходит к упражнениям и проверяет, что браузер запрашивает только разрешённые локальные данные. В практикуме она открывает очередь, возвращается назад и отменяет запрос на новую серию до подтверждения. Для повторения укажите абсолютный путь к установленному пакету Playwright и локальный адрес проверяемого портала.

```sh
node Scripts/ResearchPortal/check_article_routes.mjs --playwright "$PLAYWRIGHT" --url "$URL" --browser chromium --width 320 --control
node Scripts/ResearchPortal/check_article_routes.mjs --playwright "$PLAYWRIGHT" --url "$LAB_URL" --browser firefox --width 1360 --workspace
```

Первая команда предназначена для чтения при установленном управлении. Если управление отсутствует, опустите `--control`. Вторая команда предполагает работающий диспетчер. На сборке Windows с Qt 5 обе проверки прошли, очередь осталась пустой. В этом испытании новый расчёт не выполнялся. Просмотр уже завершённой серии отдельно проверен с имитацией ответа диспетчера.

## EN

Start with publications 28.01 and 30.01. Both archive exercises can be completed without starting the simulator. The local practicum links the Fig5 chart and signals to the queue. Select a completed result to compare the original profile against the archive. Iris2022 has separate instructions for the native application and the most recent browser series. A new series requires confirmation.

Use the commands above to check a local reader with control installed and a local practicum with a dispatcher. The Windows Qt 5 checks used Chromium and Firefox, issued no commands and left the queue empty. The completed-series view was checked separately using a simulated dispatcher response.

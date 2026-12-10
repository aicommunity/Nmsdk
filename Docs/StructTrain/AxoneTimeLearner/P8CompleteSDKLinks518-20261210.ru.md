# Полный состав Git-ссылок SDK

517 успешно завершил long-path checkout и flatten alternates корня/Bin/
Pulse/Rdk, но строгий source_closure обнаружил отсутствующую отдельную
копию Nmsdk-MotionControlLib. Worker16888,
FT134413973085714845–134413973600160609, process_error1/valid/allclosed/
noforce51.46632780006621с; proof1130байт/
d0f1ddf9958fa7fcff67df2e2a5303df156e1b30722ee4700175b418047f002c.
Backend ещё не менялся, commit не создан, оригинальный SDK сохранён.

Сверка actual runtime508.source_closure выявила семь root gitlinks:
Bin, Pulse, Rdk, Nmsdk-MotionControlLib85e4494e,
Rdk-BasicLib2927cad5, Rdk-CvBasicLibc4712978, Rdk-HardwareLibde40b008.
Итого восемь репозиториев с корнем.518 получает полный состав из настоящего
чистого source_closure исходного SDK686, проверяя также прежние четыре
точно закреплённых heads. Уже готовые независимые репозитории проверяются
без нового clone/checkout. Клонируются только отсутствующие Gitlinks с их
реальными исходными HEAD и любым объявленным sparse pattern.

Все новые clones получают local longpaths/autocrlf и прямые bounded
alternates. Alias/clean/gitlink checks сохраняются без исключений. После
полного равенства двух source_closure применяется прежний qualified515
backend и создаётся one-file projection commit. Требуются точные closed
отказы516/517; новые модели, Native, compiler и reservations запрещены.
518 source-only до серверной приёмки. Raw516/517/518 публикуются вместе;
runtime/Native gate и scientificP8 всё ещё открыты, P7 отложен.

## Фактический результат518

Worker6164,FT134413978176516824–134413978356342199,
Local\AxoneWorker-ce59bb5c-5ff8-4c07-83f5-13c20f8c918d завершился
natural0/valid/allclosed/noforce за18.012409399962053с.
Verification714байт/a594e820d12faf4ea95fff334c6e15fc2ee6a2ad589528968d0a5cc7dd0e3ff8.
Все восемь repositories чистые, initial closure точно равен исходному;
после one-file backend commit остальные семь states и старый SDK неизменны.
Projection rootfd6950fad4623217ed9661ad6aca8c5d676f0c8e опубликован в
work/axone_timelearner/516-frozen-longwall-sdk. Parent686, единственный
changed file windows_process.py, blob1415e2d051c2064bccef0bdbb2e0076fbf56ad6f
совпадает с qualified515. Git transport6objects/20237байт/
0fc65e5ab7cba6e494be6a0961a67f9bc0e2e09926e100c902b21245a81e2745
проверен локально только как Git integrity; локальных tests/builds нет.

Прямые alternates обеспечили доступ ко всем нужным объектам, но Git ещё
выводит предупреждения при обходе вложенных старых alternates. Их исходные
файлы не менялись; команды завершились0. Эти предупреждения сохраняются
в логах и не объявляются отсутствующими. Raw516/517/518 остаются на .15E
до следующей совместной Git-публикации. Новые runtime assets/manifest и
actual Native gate admission пока не выполнены, scientific_runtime_admitted=false.

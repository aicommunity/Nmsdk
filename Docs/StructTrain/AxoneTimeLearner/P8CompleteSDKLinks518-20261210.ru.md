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

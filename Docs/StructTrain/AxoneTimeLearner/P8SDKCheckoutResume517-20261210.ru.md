# Продолжение checkout новой SDK-копии

516 сохранил закрытый отказ checkout-0: worker12716,
FT134413968341920470–134413968662006244, process_error1/valid/allclosed/
noforce32.03890009992756с. Proof1060байт/
0a1089f4d8558117d7f2a847f0c5600d5c1068f0cbe5ec1adaf165663d56cb78.
Git сообщил Filename too long для исторических Docs/Reports и предупреждение
о глубине alternates. Root clone уже существует, checkout не завершён,
backend не заменён, сабмодули не клонировались. Старый SDK и Cal не менялись.

517 требует точный closed516 proof и прежний HEAD686 новой копии. Root
повторно не клонируется. Только внутри её независимых metadata включаются
core.longpaths=true/core.autocrlf=false. Ограниченный обход64 object stores
читает transitive alternates и записывает прямой список только в новый
objects/info/alternates. Исходные alternates/configs не меняются.

После проверки абсолютного собственного target разрешено восстановить
незавершённый checkout этого сгенерированного дерева через checkout -f -B
на прежний686. Чужие рабочие копии не являются target. Остальные три
репозитория клонируются впервые, получают такие же local longpaths/прямые
alternates и прежний Bin sparse pattern. Затем сохраняется протокол516:
четыре чистых базы, один qualified515 backend, отдельный one-file commit,
полный clean source_closure и неизменность старого SDK. Научные процессы,
сборки и reservations запрещены. Source517 ещё не проверен и не исполнялся.
Raw516 logs/results сохраняются на .15E и подлежат Git-публикации вместе
с итогом продолжения. FullP8/runtime/gate admission остаются открытыми.

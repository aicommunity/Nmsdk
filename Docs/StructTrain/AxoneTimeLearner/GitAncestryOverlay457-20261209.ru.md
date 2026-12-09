# История Git для неизменённого execution SDK P7

Preflight456-03 сохранила3/3 целевых checks,4 прежних и правильную identity
ожидания453. Whole preflight отрицателен: исходный source_provenance впервые
обнаружил, что в минимальном shallow SDK нет author434 commit/tree. На модели
этот отказ не сказался: Native/Train не запускались. Proof54852B,
SHA c58dbf6e82f7345e45f14047927e58876bf36322075373c7b94c5cea1ad8920d.

Root746171d0de46eba27c8c367fe99273c4753fc139 и Bin0132b37421544ea1f650c7c05c2cb4e25d73e745
действительно являются предками execution4683d09e/Fade7f5a; это проверено по
настоящим объектам локальных Git-репозиториев. Экспортируются только10822+1739
commit objects и по2 корневых tree, без файлов исходников или результатов.
Пакеты2161270B и355366B остаются вне Git проекта. Новые private bare stores
не имеют remotes/alternates; исходные SDK objects, refs, shallow и working files
не изменяются. В дочерние Git процессы передаются внешний object search path,
пустой shallow overlay и запрет replace objects/lazy fetch.

Git допускает отдельный shallow-файл через переменную окружения; механизм
описан в [изменении самого Git](https://github.com/git/git/commit/d43b9acb05b666627e63f9e5fe25a818ca4c2aba).
Существующий пустой файл может давать is-shallow=true: это не означает
наличия graft boundary. Проверяется реальный merge-base, исходный Bin gitlink
и тот же неизменённый source_provenance, а не только информационный флаг.
Изолированные transport receivers показали baseline exit1 и overlay exit0.

Серверная457 принята: Worker2072,
FT134413248350101984→134413248499327405,
natural0/valid/allclosed/noforce14.958842с. Проверены все16740 конфигов;
они ссылаются на одну точную пару434. Исходная проверка provenance успешна.
Внешний admission4001B SHA9cae5b41822819f9f1bd8a9c914750a26d7bb0d35ec787643ba61070e68ab5d6;
proof2606B SHA23b4e33f74cafda041c7fb55471ed3839d5cbb40b2b105e3554932b4cb024466.
Оригинальные SDK refs/HEAD/status/shallow совпали до и после. Без overlay
прежняя неполнота SDK продолжает обнаруживаться; она не скрыта переписыванием.

Новая operational попытка04 явно включает closed457, его environment и
все private pack/index/reverse-index records в source binding и Bin config.
После свежего полного допуска их наследуют также исходные slot и Native
supervisor. Повторять3/4/7 принятых source suites не требуется: отдельно
объявлен1 actual04 entry/history case. Ни metadata457, ни этот case не
заменяют настоящие1+10, научные16740/1674 или полный P8.

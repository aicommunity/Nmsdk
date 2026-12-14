"""Scope the single-parent context and the remaining merges using both sides of each change."""
from parallel_parents import read,blobs,zero,lab,write,Counter,defaultdict
import re

# Identifiers refer to the first, frozen File-Assessment inventory.
notes="""460e2f3ce9|Контроллер точного шага и завершение такта. Взята гарантия публикации события. См. Calculation-Completion.csv.
ec8d0cd925|Добавлен GetEnvironment с извлечением shared_ptr. Ожидание канала и публикация события не меняются.
9f2744cde2|Перемещён include type_traits для signum. Ввод чисел не меняется.
8d2650dc5b|Изменение очистки и повторного открытия журнала. Политику внешней паузы оставляем прежней.
003e926b92|Оба файла совпадают при игнорировании пробелов перед концом строки.
5b9e42430a|Переход приложения и списка получателей на shared_ptr. Связи с вычислением тайм-аута не обнаружено.
474947045e|Оформление методов матрицы и комментариев. Исправление переноса строк проверено отдельно в Resize-Control.csv.
27ccbb4319|Изменён запуск с boost::thread на std::jthread. Самоожидание внутри AfterCalculate не исключено этим выбором.
4ddc162f4c|Перегрузки Assign полагаются на результат Resize. Проверять обе размерности до записи. Сохранять матрицу при отрицательных значениях. См. Shape-RU.md.
517a1247ee|Совместимость обозначений значений перечисления состояния. Условия переходов сохранены.
6479703e27|Регистрация внешнего управления NNeuronAxoneTimeLearner. В состав опубликованного одиночного нейрона не входит.
6a0f8416c3|В этом файле добавлена регистрация NAxoneTreeChain. Отдельная модель выхода.
aaa8b9e159|Диагностический пропуск всей перестановки из переменной окружения. Не сохраняет автоматический порядок в режимах 1 и 2. См. Results/Order.
c4ab1d2beb|Профиль опыта по переменной окружения изменяет выделение, распад либо сопротивление. Для повторяемости оставлены явные UProperty и сохранение в XML.
9f3c513119|Восстановление русских комментариев. Не задаёт новых физических параметров.
1de63d057c|Очистка времени импульса при сбросе. В итоговом варианте также сохраняется полный набор одновременных событий. См. PulseEvents.
a81073c4af|Обновление индекса мембран в порядке расчёта. Дополнено восстановлением ссылок на тело. См. Results/Order.
95c9417639|Раздельные классы возбуждающих и тормозных синапсов с общим резервным классом. Для проверенных схем хватает явных компонентов и отдельных параметров.
5423fc3207|Сохранение порядка ручной схемы. Требуется также восстановление индексов и ссылок на тело. См. Results/Order.
40f09a2f9d|Отдельное симметричное торможение и обучение цепочки. Не приравнивать к параметрам CSNM по одному совпадению ёмкости.
35cd0748a6|Регистрации с разными ёмкостями и асимметричными сопротивлениями для обучения. Нет основания заменять ими общие параметры.
15d9606ce7|Регистрация записи динамики классификатора. В расчёт одиночного нейрона не переносится.
8c04814f74|В NPulseLibrary вызов Build заменён ApplyElementDefaults. Проверять только вместе с режимом UseElementDefaults той ветки.
780ffc7fee|Регистрация с торможением 2,5 и неравными сопротивлениями. Отличается от статьи при той же ёмкости.
35984a2b56|Регистрация AsymRm с ёмкостью 1e-9. Неравные сопротивления каналов и синапсов.
6f12f04a7f|Регистрация AsymRm с ёмкостью 2,5e-10. Отличается также отношением сопротивлений.
5bea09d84d|Изменение шага схемы между синапсами и каналами. Расположение исследовательских проектов проверяется отдельно.
7089ecca07|Размещение узлов внутри мембраны. Сравнение координат не определяет уравнение.
dc14cc2bb8|Размещение элементов нейрона. Сохранены координаты имеющихся проектов.
6f8342a5d7|Отдельное задание характеристик двух каналов при сборке. Использовать для исследования асимметрии отдельно от общего XML.
c16a442076|Регистрация варианта с торможением и ускоренными звеньями. Не заменять прототип Bio.
71ca792bd0|Отдельные классы аксонов. Время передачи аксона не включено в измерение дендритной задержки.
f50c5341b9|Опциональная установка параметров звеньев при Build. Наборы для обучения отличаются от публикации. Проверять численные значения независимо от имени.
279116d870|Отдельная регистрация NNeuronTimeLearnerBranch. Не меняет уравнения проверяемых прототипов.
ccbbb28ce5|Модификация владения и проверки времени жизни указателей. Не переносить смену модели владения целиком.
f4aea76cb7|Проверка this внутри метода не обеспечивает корректного обращения к отсутствующему экземпляру. Не переносить.
9adedb3cf5|Проверки индексов и наличия каналов в мембране. Отдельный вопрос интерфейса доступа к элементам.
d8a07ac396|Массовое изменение установки Storage, Default и создания вложенных экземпляров. Проверка действующих прототипов в Parameters/Lifecycle-Summary.csv.
2a91df3145|Возврат временных объектов при создании образцов. Не переносить без соответствующего варианта хранилища.
c8f19a6802|Передача действующего владельца и shared_from_this при обновлении канала. Зависит от механизма владения ветки.
f028122ede|Проверка и присвоение Storage до инициализации объектов. Исследованные прототипы созданы в действующем хранилище.
f6fdcb5c0e|Изменено получение Storage при копировании. Действующий вариант проверен по Build копии.
f5e2cc8108|Уточнение пространства имён и типов объектов хранилища. Оценивать совместно с версией Rdk.
603710bb52|Переход на safe_shared_cast. Не переносить вспомогательную инфраструктуру совместно с численной правкой.
d09de2a729|В NPulseLibrary создаются и инициализируются явные образцы Bio и Bio2. Оба сопротивления остались 86 МОм. Прочие указанные файлы совпадают без пробелов конца строки.
7baca5e4ed|Переход к shared_ptr. Массовое изменение типов владельцев не является независимым режимом расчёта.
c4d5d5fff6|Изменение доступа к владельцам и свойствам. Проверять значения через жизненный цикл конкретной сборки.
38f7138fc1|Отладочная запись сигналов. Используем общий снимаемый после такта ряд с независимым регистратором.
0ffe078457|Изменение интерфейса входных данных и обращения к потенциалу. Делитель зоны проверяется по фактическим входам.
81ba72eeed|Связи канала через имена объектов вместо идентификаторов. В опытах проверены имена и пути после загрузки.
8095536786|Ранняя замена индексов входов и выходов именами. Не вводить второй формат связей в проектах.
704ecfe98f|Загрузка темы и доставка настроек Watch. Снимки после расчёта не реализованы этими строками.
83c840d6b2|Включение файлов редактора графиков и шаблонов Watch.
260c82d9db|Включение отображения внешних получателей.
7f771af457|Включение прокладки связей диаграммы.
81527915b3|Включение внешних источников диаграммы.
b514859a96|Условное подключение NeuroModelerGuiQt.
71cee47198|Регистрация виджетов и подключение NeuroModelerGuiQt.
9dc6551dcd|Изменение каталога готовой сборки.
e7b077c994|Печать Qt и настройки отладки.
335ff5454d|Инициализация glog.
55adaad7ed|Передача указателя приложения в виджет.
62354fa32f|Удаление вызова delete для индикатора.
9255096863|Смена типа контейнера резервных компонентов.
425c31f512|Создание исходного приложения. Отдельная точка вызова снимка добавлена позднее."""
memo=dict(line.split('|',1) for line in notes.splitlines())


def review():
    bykey=defaultdict(list)
    for r in read('Parent-Comparison'):bykey[r['repository'],r['commit'],r['path']].append(r)
    items=[r for r in read('File-Assessment') if r['assessment'].startswith(('context:','merge:'))]
    changes={(r['repository'],r['sha'],r['path']):r for r in read('File-History') if r['relative_to_base']=='parallel'}
    records=[]
    items=list({(r['repository'],r['commit'],r['file']):r for r in items}.values())
    for repo in sorted(set(r['repository'] for r in items)):
        pairs=[(repo,r['commit'],r['file']) for r in items if r['repository']==repo]
        refs={b for k in pairs for r in bykey[k] for b in (r['parent_blob'],r['result_blob'])}
        content=blobs(lab/(repo+'.git'),refs)
        def lines(sha):
            return Counter(x.rstrip() for x in content[sha] if x.strip())
        for key in pairs:
            _,sha,path=key
            x=changes[key]
            ps=bykey[key]
            assert ps and all(p['result_blob']==x['new_blob'] for p in ps)
            exact=' '.join(p['parent_index'] for p in ps if p['same']=='True')
            new=lines(x['new_blob'])
            prev=[lines(p['parent_blob']) for p in ps]
            plus=new.copy()
            minus=prev[0].copy()
            for p in prev:
                plus &= new-p
                minus &= p-new
            diff=[(s,d) for d,count in [(b'+',plus),(b'-',minus)] for s in count]
            pattern=rb'NMSDK_EDUCATION|EducationTest|SaveProject\b|FitToView\b|\.grab\(|->grab\(|screenshot|setlocale|QLocale|LC_NUMERIC|PauseChannel|WaitForCalc|IsCalcFinished|IsCalculationFinished'
            matches=sorted(set(token.decode('ascii') for s,_ in diff for token in re.findall(pattern,s,re.I)))
            ref=sha[:10]
            if exact:
                reason='Содержимое совпадает с указанным родителем. Самостоятельной редакции файла при слиянии нет.'
                kind='inherited'
            elif len(ps)>1:
                kind='merge'
                if ref in ('df505ffc33','af33139ebd'):reason='Новая строка 303 задаёт исключения фильтра GoogleTest для исследований аксона.'
                elif ref=='c7f296cd06':reason='Изменения контроллера сопоставлены в Alternative-Fixes.csv и Calculation-Completion.csv.'
                else:reason='Объединены строки родителей. Состав и повторяемость строк проверены отдельно от их порядка.'
            elif repo!='Nmsdk' or path.startswith('App/NeuroModeler/') and ref in memo:
                kind='review'
                reason=memo[ref]
                if path=='Core/NPulseSynapse.cpp':
                    if ref=='f50c5341b9':
                        reason='Пересчёт VDissociationTC при изменении свойства без сброса. Для SecretionTC в этой версии ещё выполняется повторная сборка. См. Timing-Results.csv.'
                    if ref=='6f8342a5d7':
                        reason='Пересчёт VSecretionTC сохраняет концентрацию. Применён вместе с обновлением обоих коэффициентов при Reset и проверкой значений. См. Timing-RU.md.'
            elif path.startswith('App/NeuroModeler/'):
                assert zero in (x['old_blob'],x['new_blob'])
                kind='snapshot'
                reason='Удаление или возврат целого файла графической программы. Проверены идентификаторы снимков и сохранения.'
            elif path=='App/NeuroModelerConsole/main.cpp' and ref in ('91377b79fe','288573ef69','acfd2c62cf','1b3e2d5186'):
                kind='console-options'
                reason='Уточняются совместимые ключи запуска. Изменения cliSaveProject относятся к выбору режима.'
            elif path=='App/NeuroModelerConsole/main.cpp' and ref in ('d8adc14eec','01054cf097','3bae74719e'):
                kind='console-autosave'
                reason='Промежуточное сохранение по модельному времени. Сохранять по окончании в режиме -S один раз.'
            elif path=='App/NeuroModelerConsole/main.cpp' and ref=='0dbfb27e07':
                kind='console-finish'
                reason='Флаг выхода из INI или командной строки и остановка таймера. См. Console-Finish.csv.'
            elif path=='App/NeuroModelerConsole/main.cpp' and ref=='c7d2b19b26':
                kind='console-wait'
                reason='Внешнее наблюдение и PauseChannel из приложения. Не является самоожиданием из AfterCalculate.'
            elif path.endswith('CMakeLists.txt'):
                kind='build'
                reason='Другой файл сборки. Совпадает имя CMakeLists.txt. Не включать в число правок точки вызова в App/NeuroModeler.'
            elif path.endswith('.py'):
                kind='other-script'
                reason='Самостоятельный сценарий вне Scripts/Education. Проверены маркеры тестового интерфейса.'
            else:
                kind='other-main'
                reason='Другая точка входа приложения. Проверены маркеры графической диагностики, локали и завершения.'
            assert not any(m.lower().startswith(('nmsdk_education','educationtest')) for m in matches),key
            records.append([repo,sha,x['time'],x['witness_ref'],path,kind,exact,sum(plus.values()),sum(minus.values()),
                            ' '.join(matches),x['subject'],reason])
    write('Context-Review','repository commit date witness file scope equal_to_parent added_count removed_count markers subject decision',records)
    print(Counter(r[5] for r in records))
    print(Counter((r[5],r[9]) for r in records if r[9]))
if __name__=='__main__':review()

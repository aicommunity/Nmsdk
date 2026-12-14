"""Summarize branch evidence and diagnostic logs after the sequential campaign."""
from history import *
def rows(name):return list(csv.DictReader((out/(name+'.csv')).open(encoding='utf-8-sig')))
fixes="""1699d365b9|Смена формы MDMatrix|Перенос только сохранённых строк|Чтение новых строк со старым шагом|Ограничить перенос пересечением форм, пропустить неизменные строки и пустые блоки|Воспроизведено на матрице кабельного канала 160×27 → 637×4
d27ba4c565|Самоожидание|Локальный Pause|FinishScope отменяет ожидание у своего потока|Локальный Pause|В контроллере внешнее ожидание и запись журнала. Блок all_stopped пуст. Локальная пауза работает и при ThreadMode=0
561986e9f3|Кэш текста и атрибутов|Общий сброс при смене позиции и записи|Сброс части кэша текста|Централизованный сброс|Смена узла с тем же именем и изменение атрибутов покрыты тестами
2732a08a83|Потеря мантиссы|Точность MDMatrix|Классическая локаль, max_digits10|Сохранить формат и строгий разбор|Одна точность потока не устраняет частичного чтения
1ae99fef95|Матрицы и векторы|Расширенная точность|Типозависимая точность|Сохранить max_digits10 и проверять размер|Временный вектор до изменения матрицы
1baf0a7956|Локаль|Временное изменение локали процесса|from_chars для части типов|Общий разбор без setlocale|Принимаются точка и запятая, проверяется весь токен, диапазон и конечность
cb6fe50da9|Целые числа|Расширенный промежуточный тип|Остались узкие преобразования|Чтение сразу в целевой диапазон|Не принимать знак минус у беззнакового или переполнение
8ebf64dd39|XML|BOM и проверка корня|Не все ошибки доходили до вызывающего кода|Снять BOM до разбора и вернуть результат Load|Не заменяет валидацию схемы
da4f2b9ef6|Границы строк матрицы|Нет лишних разделителей|Формат без конечной табуляции|Сохранить прежнее представление|Старые пробелы по краям допустимы
26129caa57|Сравнение типов|Целочисленные домены в сравнителе|Десериализация|Не переносить сравнитель|Разные уровни. Тестировать непосредственно строки XML
99c58b01bb|Межплатформенные имена|Сравнение альтернативных имён типов|Тип свойства известен компилятору|Не переписывать типы старых документов|За пределами чтения чисел
b0a31b889c|Числовые теги Rdk|Правка с сохранением нестандартного синтаксиса|Строгий внешний парсер|Только локальная диагностика на копии|Не переносить результат преобразования в Bin
5adbd00115|Устаревший коэффициент синапса|Пересчёт при сбросе|Только при сборке|Пересчитать обе постоянные при AReset|На 8 кГц первый шаг даёт 6.25 нСм при Rs=20 МОм
746ea9ffe5|Новые дочерние элементы|Инициализация новых синапсов при перестройке|Ready не гарантирует Init|ABuild и AReset мембраны инициализируют её активных пропущенных детей|Также касается канала IaF. Отключённые дочерние объекты не включаются
e2757148a6|Готовность мембраны|Отказ от переключения числа синапсов|Сборка готового прототипа|Не использовать искусственное переключение|Прямой контроль init и проводимости
8802d5de|Время генератора|Фиксация 1.44 мс для стабилизатора|Безусловная запись при смене флага|Фиксировать только при включении|При выключенном стабилизаторе пропустить потенциал на вход интегратора
f974a15291|История событий|Устранение фиктивного времени ноль|Графики по уровню|Не использовать список времён для определения фронтов|Диагностика использует реальные уровни и отдельную колонку событий
5834f28125|Типовая длительность|Дополнительная настройка синапса|Длительность входного прямоугольника|В опытах подавать сигнал уровня|Нет оснований менять все сохранённые длительности
95b0a2a353|Конфигурации после пересохранения|Частичные правки проектов|Адресное восстановление скаляров|Отмечать совпадения по XPath|Проверять путь и класс при переносах
70227d8989|Конфигурации|Восстановление компонентов|Восстановление отдельных чисел|Не переносить ветку|Состав компонентов проверять отдельно
e037c56f18|Конфигурации|Восстановление моделей и связей|Восстановление отдельных чисел|Не заменять проекты целиком|Решение по каждому скаляру в Configuration-Decisions"""
write('Alternative-Fixes','commit issue previous baseline decision argument',[line.split('|') for line in fixes.splitlines()])
h=rows('File-History')
e=defaultdict(set)
for r in h:e[(r['repository'],r['path'],r['change_id'])].add(r['sha'])
write('Equivalent-Changes','repository file change_id commits',[(n,p,d,' '.join(sorted(v))) for (n,p,d),v in e.items() if len(v)>1 and d])
labels={line.split('|')[0]:line.split('|')[1] for line in fixes.splitlines()}
def describe(r):
    for k,item in labels.items():
        if r['sha'].startswith(k):return item
    if len(r['parents'].split())>1:return 'merge: compare against each parent'
    return 'context: manual equivalence not established'
write('File-Assessment','repository commit file assessment',[(r['repository'],r['sha'],r['path'],describe(r)) for r in h if r['relative_to_base']=='parallel'])
tests=[]
scratch=Path('.lab')
for label in ('base','parallel','current','selected'):
 path=scratch/f'xml-{label}.log'
 raw=path.read_text(encoding='utf-8',errors='replace')
 for test in re.findall(r'\[ RUN\s*\] (\S+)',raw):
    tests.append(['XML-overlay',label,test,'pass' if re.search(r'\[\s*OK\s*\] '+re.escape(test)+r' ',raw) else 'fail','same ABI'])
for line in (scratch/'pause-run.log').read_text().splitlines():
 name,vals=line.split()
 for task,actual,target in zip(('own wait warnings','external stall warnings','single mode still running','metadata calls'),vals.split(','),'0104'):
    tests.append(['Pause-event-double',name,task,'pass' if actual==target else 'difference',actual])
for log in ('Test_MatrixNodeTextFormat','Test_UProperty_DirectUpdateVisibility'):
 raw=(scratch/('Reshape-'+log+'.log')).read_text(encoding='utf-8',errors='replace')
 for test in re.findall(r'\[\s*OK\s*\] (\S+)',raw):tests.append(['compiled',log,test,'pass',''])
for line in (scratch/'analytic.log').read_text().splitlines():
 tests.append(['standalone','reference',line[5:],'pass' if line.startswith('PASS') else 'fail',''])
for line in (scratch/'screens6.log').read_text().splitlines():
 if ' cycles ' in line:tests.append(['application','three saves',line.split()[0],'pass',line.split()[-1]+' fields after normalization'])
for i in range(76):
 d=scratch/'configuration'/str(i)
 log=(d/'run.log').read_text(encoding='utf-8',errors='replace') if (d/'run.log').exists() else ''
 miss=sorted(set(re.findall('name not found: (\\w+)',log)))
 verified=(d/'verified').exists()
 name=(d/'verified').read_text(encoding='utf8') if verified else str(i)
 tests.append(['project copy',str(i),name,'timeout' if not i and not verified else 'failed' if not verified else 'incomplete registration' if miss else 'exited',' '.join(miss)])
for table in ['Resize-Control','Thread-Control']:
 for r in rows(table):
    tests.append([table,r['version'],r['scenario'],r['result'],r['observation']])
for r in rows('Full-Profile'):
 tests.append(['Complete registry',r['exit'],r['project'],'failed' if r['exit']!='0' else 'completed with diagnostic' if r.get('invalid_cable_grids') else 'exited',r['missing_classes'] or r.get('invalid_cable_grids','')])
write('Regression-Results','suite version test result detail',tests)
print(Counter((a[0],a[3]) for a in tests),len(e))

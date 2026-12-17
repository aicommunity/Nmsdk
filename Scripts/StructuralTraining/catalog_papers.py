"""Citations and evidence levels for the offline structural training catalogue."""
site = 'https://neuromodeler.ru/index.php?Itemid=677&id=44&lang=ru&option=com_content&view=article'


# Keep author metadata in the research sources only. Shipped bibliographic
# links can point to the paper by title, journal, year and DOI.
source_surnames = set()


def paper(key, authors, year, title, source, doi, abstract, experiments):
    source_surnames.update(a.split()[-1].casefold() for a in authors.split(','))
    url = 'https://doi.org/' + doi if doi else site
    return dict(id=key, year=year, title=title, issue=source,
                citation=f'{title}. {source}.' + (f' DOI {doi}' if doi else ''),
                doi=doi, abstract=abstract, url=url, experiments=experiments, related='')


publications = [
    paper('incremental22', 'Е. А. Ерёменко, А. М. Корсаков, А. В. Бахшиев', 2022,
          'The incremental learning algorithm for compartmental spiking neuron model',
          'Journal of Physics: Conference Series, 2022, 2388(1), 012036', '10.1088/1742-6596/2388/1/012036',
          'Обученный нейрон получает второй пример того же класса. На выборке Iris можно проследить, как сначала расширяется область распознавания, а затем теряется реакция на первый пример. В статье этот результат сопоставлен с обучением на среднем паттерне. Воспроизведение использует сохранённые конфигурации и современный вычислитель.',
          {'epochs': 'Табл. 1 · этапы 1–14', 'mean': 'Табл. 1 · среднее', 'snapshots': 'Архив · 14 структур', 'cold': 'Подготовка структуры', 'additional': 'Связанный протокол'}),
    paper('method23', 'А. М. Корсаков, Л. А. Астапова, А. В. Бахшиев', 2023,
          'The Method of Structural Adaptation of the Compartmental Spiking Neuron Model',
          'Cyber-Physical Systems and Control II. Lecture Notes in Networks and Systems, 2023, vol. 460. Springer',
          '10.1007/978-3-031-20875-1_51',
          'Задержки входных разрядов компенсируются изменением структуры нейрона. Кривые потенциалов позволяют различить выравнивание моментов максимумов и последующее изменение амплитуд. В современных примерах эти процессы могут идти одновременно. Иллюстрации объясняют механизм, численное совпадение разных реализаций здесь не предполагается.',
          {'principles': 'Рис. 2–7 · механизм', 'recognition': 'Рис. 8–9 · механизм', 'cold': 'Применение метода'}),
    paper('classifier22', 'А. М. Корсаков, Л. А. Астапова, А. В. Бахшиев', 2022,
          'Применение сегментной спайковой модели нейрона со структурной адаптацией для решения задач классификации',
          'Информатика и автоматизация, 2022, 21(3), 493–520', '10.15622/ia.21.3.2',
          'Сеть нейронов с адаптируемыми дендритами сопоставляет вход с несколькими прототипами. В статье рассмотрены Iris, MNIST и данные подводного аппарата. Лабораторные серии MC и спайковый классификатор демонстрируют подход на Iris с собственным разбиением выборки.',
          {'multiclass': 'Iris · вариант', 'spike': 'Связанная реализация', 'calibration': 'Расширение методики'}),
    paper('strategy23', 'А. М. Корсаков, Т. Т. Исаков, А. В. Бахшиев', 2023,
          'Strategy of Incremental Learning on a Compartmental Spiking Neuron Model',
          'Optical Memory and Neural Networks, 2023, 32(S2), S237–S243', '10.3103/S1060992X23060073',
          'Сохранение ранее выученной реакции служит отдельным критерием последовательного обучения. В лаборатории можно сравнить ответы на оба паттерна при разных способах дообучения. Примеры тематически связаны с публикацией, привязка к её конкретной серии не установлена.',
          {'additional': 'Связанный метод', 'epochs': 'Для сопоставления'}),
    paper('adapt21', 'А. В. Бахшиев, А. М. Корсаков, Л. А. Астапова, Л. А. Станкевич', 2021,
          'Структурная адаптация сегментной спайковой модели нейрона',
          'Нелинейная динамика в когнитивных исследованиях — 2021. Труды VII Всероссийской конференции. Нижний Новгород, ИПФ РАН, 2021, с. 30–33', '',
          'Изменяя состав дендритов, модель настраивается на определённую последовательность входных событий. Демонстрация позволяет проследить перестройку по итерациям в текущей версии NeuroModeler. Ссылка ведёт на библиографический указатель, позиция 23.',
          {'principles': 'Иллюстрация метода', 'cold': 'Связанная реализация'}),
    paper('history17', 'А. В. Бахшиев, Ф. В. Гунделах', 2017,
          'Application the Spiking Neuron Model with Structural Adaptation to Describe Neuromorphic Systems',
          'Procedia Computer Science, 2017, 103, 190–197', '10.1016/j.procs.2017.01.057',
          'Исторический контекст развития структурной адаптации в нейроморфных системах. Современная демонстрация показывает, как геометрия входных ветвей влияет на распознавание. Исходная реализация 2017 года здесь не воспроизводится.',
          {'principles': 'Исторический контекст'})]

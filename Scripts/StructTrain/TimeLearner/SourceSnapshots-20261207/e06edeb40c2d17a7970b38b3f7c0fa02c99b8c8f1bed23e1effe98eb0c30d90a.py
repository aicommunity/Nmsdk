from pathlib import Path
import json
D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner')
p=D/'Core12RecognitionPrimary-20261203.ru.md';s=p.read_text('utf8');s=s.replace('Архивная часть закрыта. Независимое восстановление и численный пересчёт\n24 фаз/192 предъявлений, а затем временные рисунки остаются следующими\nконкретными действиями. Это архив распознавания; он не подменяет отдельную\nпроверку полноты исходных Train-архивов всех12 условий.','Архивная часть и [независимое чтение24 фаз/192 предъявлений](Core12IndependentReader-20261203.ru.md)\nзакрыты. Все3380 файлов восстановлены; счётчики и времена выходов\nпроверены по реальным наблюдениям. Временные рисунки имеют собственную\nприёмку. Это архив распознавания; он не подменяет отдельную проверку\nполноты исходных Train-архивов всех12 условий.');p.write_text(s,'utf8')
p=D/'ScientificEvidenceCredit-20261203.ru.md';s=p.read_text('utf8');s=s.replace('Независимый численный пересчёт этого комплекта и приёмка рисунков ещё\nтребуются. Полнота Train-архивов проверяется отдельно.','Независимо восстановлены все3380 файлов, пересчитаны24 оценки и192\nпредъявления; все счётчики совпали. [Времена целевого выхода](Core12IndependentReader-20261203.ru.md)\nпроверены для каждого условия. Приёмка рисунков и полнота Train-архивов\nпроверяются отдельно.');p.write_text(s,'utf8')
p=D/'AcceptedCompletionOrderProgress-20261202.ru.md';s=p.read_text('utf8');s+='''

Независимое чтение основного Gen/PSI-блока завершено на .14:
3380 файлов,24 фазы,192 полных предъявления; все счётчики совпали.
Проверены реальные времена выходов: девять моделей отвечают раньше
последнего входа, три Classic/Rs —после него. Исходный критерий TP
и отдельные FP не изменены. Подготовлены12 внешних одномодельных пакетов
рисунков, чтобы сохранить разные пороги и масштабы.
[Результаты и внешние ссылки](Core12IndependentReader-20261203.ru.md).

Для всех12 состояний зафиксирован конечный графический блок:
по16 предъявлений одной модели, Soma и LT, всего384 набора рисунков.
Четыре Gen-случая отрисованы; публикация кэшей выполняется отдельно,
восемь PSI-случаев ещё ожидают исполнения. Общая научная матрица этим
ограниченным блоком не подменяется.
[Точные условия и фактические состояния](Core12GalleryDeclaration-20261203.json).
''';p.write_text(s,'utf8')
p=D/'AlgorithmDescriptions/revision7/authoring-status-20261202.json';d=json.loads(p.read_bytes());d['core12_verified_readback_inputs']={'source':'../../Core12IndependentReader-20261203.ru.md','complete_observations':192,'phases':24,'models':12,'all_counts_match':True,'models_with_target_before_last_input':9,'models_with_target_after_last_input':3,'criterion_unchanged':True,'figure_declaration':'../../Core12GalleryDeclaration-20261203.json','DOCX_content_integrated':False,'all_figures_and_page_QA_complete':False};p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
print('Updated accepted evidence and DOCX source journal; existing Word files unchanged.')

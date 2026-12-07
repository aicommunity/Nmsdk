from pathlib import Path
import sys,os,json,hashlib,shutil
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');V=R/'Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7';A=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-02-revision7-authoring-a1');T=Path(os.environ['TEMP']).resolve()
def load(p):return json.loads(Path(p).read_bytes())
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf8')
def card(p,root):
 raw=p.read_bytes();return dict(path=p.relative_to(root).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
selected=load(T/'tl-Ns16-selected-visuals-20261202.json')['selected'];figs=load(V/'figures-Classic.json')
specs={
 ('classic-ns-asymrm-c1nf','soma'):('ns-c1-soma','Соматические отклики целевой пачки при C=1 нФ','На рисунке {figure:ns-c1-soma} показаны полные положительные области потенциалов четырёх участков сомы при предъявлении целевой пачки. Оранжевые отметки соответствуют четырём входам; красная линия указывает выход до последнего из них.','Короткие реакции участков 1, 2 и 4 сходны, тогда как на третьем участке виден более широкий отклик. Выход возникает после третьего импульса; четвёртый ещё не предъявлен. Более поздние колебания потенциала не дают дополнительного зарегистрированного выхода.'),
 ('classic-ns-asymrm-c1nf','lt_potential'):('ns-c1-lt-event','Преждевременный выход LT при C=1 нФ','На рисунке {figure:ns-c1-lt-event} увеличен участок фактического сигнала решения около раннего выходного события. Точки показывают записанные отсчёты, зелёная линия — установленный порог; слева сохранён полный отрицательный возврат после события.','Выход отмечен приблизительно в 0,248 с от первого импульса, за 232 мс до последнего входа. На этом коротком увеличении входных отметок нет: предыдущий вход был раньше показанного интервала. Положительная область справа позволяет рассмотреть рост к порогу, не скрывая величину последующего возврата слева.'),
 ('classic-ns-tau-h0-cquarter','soma'):('ns-quarter-soma','Соматические отклики целевой пачки при C=0,25 нФ','На рисунке {figure:ns-quarter-soma} приведены реакции всех четырёх участков сомы на целевую пачку профиля C=0,25 нФ. Красная отметка расположена после четвёртого входа; положительные колебания после выхода показаны во всём окне.','На первом участке видны также более поздние положительные максимумы. Они не сопровождаются новыми выходными событиями в этом наблюдении. Максимум отдельного участка сомы поэтому нельзя подставлять вместо фактического сигнала решения нейрона.'),
 ('classic-ns-tau-h0-cquarter','lt_potential'):('ns-quarter-lt-event','Выход LT после окончания пачки при C=0,25 нФ','На рисунке {figure:ns-quarter-lt-event} одновременно видны последний входной импульс и следующий за ним выход LT. Увеличение положительной области сохраняет исходные точки по обе стороны порога; левый график показывает полный диапазон потенциала.','Последний вход начинается в 0,480 с от первого импульса, выход зарегистрирован в 0,4825 с. Разность 2,5 мс подтверждает поздний целевой ответ этой модели. Она сама по себе не доказывает разделимость остальных паттернов: в том же Test два из семи отвлекающих примеров дают FP.')
}
for row in selected:
 ident,caption,before,after=specs[(row['case_id'],row['source'])];source=Path(row['local_path']);raw=source.read_bytes();assert hashlib.sha256(raw).hexdigest()==row['file']['sha256'];dest=A/'assets'/(ident+'.png')
 if dest.exists():assert dest.read_bytes()==raw
 else:dest.write_bytes(raw)
 figs['figures'][ident]=dict(file=card(dest,A),before=before,caption=caption,after=after,source=5,maximum_height_mm=175 if row['source']=='soma'else 115,provenance=dict(source_catalogue_sha256='6023144713cb0f01601353b22b90de77ce2dcb5320d3984a6f721fd4972793b1',source_primary_sha256='5176dcc246ef1cce48696c97f8463bfe0b73749b86ca68e8df172d75135266f1',canonical_cache='ClassicNsPair48-ScientificFigures-20261202-r2',source_figure=row['file'],selected_visual_QA=True))
save(V/'figures-Classic.json',figs)
p=V/'ClassicResults.ru.md';s=p.read_text('utf8');needle='## Настройка числом синапсов';addition='''Отдельно проверяются сбалансированные порядки, в которых меняются
непосредственные предшественники цели. В первых десяти законченных
условиях все восемь порядков со сбросом дали 1 TP, 0 FP, 0 FN и 7 TN.
Два законченных порядка с сохранением динамики дали соответственно
2 и 1 FP, при позднем целевом выходе через 2,5 мс. Это промежуточный
результат незаконченной серии, а не итог всех шестнадцати условий.
В новой серии используется отдельно проверенное окружение после смены
системных библиотек; прежние восемь контрольных реакций совпали побайтно.
Это не доказывает универсальную эквивалентность окружений. Внутри новой
серии парные reset/preserve имеют одинаковые модель, порог и порядок;
прежний нулевой FP циклических условий не переносится автоматически
на другие последовательности [3].

''';assert s.count(needle)==1;s=s.replace(needle,addition+needle)
needle='Обе оценки получены с порогом, подобранным на той же матрице,\nи его отдельной фактической проверкой [5].';assert s.count(needle)==1;s=s.replace(needle,needle+'''
Независимый повторный анализ сохранённых полных временных рядов
подтвердил обе оценки. Все паттерны обоих Test имеют отдельные
соматические и LT-графики во внешнем отчёте; ниже подробно разобраны
целевые реакции двух моделей.

:::figure ns-c1-soma

:::figure ns-c1-lt-event

:::figure ns-quarter-soma

:::figure ns-quarter-lt-event
''');p.write_text(s,'utf8')
for topology in ['Classic','Branch']:
 p=V/('recipe-'+topology+'.json');recipe=load(p)
 recipe['bibliography'][2]+=' Предварительные новые сбалансированные условия Classic/Rs: ClassicRsBalancedRuntime5-20261202.ru.md; серия ещё не завершена и имеет отдельный runtime.'
 recipe['bibliography'][4]='Classic/Ns: ClassicNsEffectiveParameters-20261201.json, каталог Worker4-ClassicNs-Cpair-48-complete-primary-20261201.json и независимая сверка ClassicNs48IndependentReader-20261202.ru.md. Все48 наблюдений повторно проверены; полные рисунки двух итоговых Test размещены в кэше ClassicNsPair48-ScientificFigures-20261202-r2 на disk2tb. Полная визуальная приёмка рисунков ещё не завершена.'
 for key in ['formulas','figures','runtime_lock']:recipe[key]=card(R/recipe[key]['path'],R)
 for chapter in recipe['chapters']:chapter['file']=card(R/chapter['file']['path'],R)
 save(p,recipe)
status=load(V/'authoring-status-20261202.json');status['current_recipe_changed_since_last_render']=True;status['new_Classic_Ns_illustrations']=4;status['latest_drafts_still_require_regeneration_and_all_page_QA']=True;save(V/'authoring-status-20261202.json',status)
print('Added four reviewed Ns images to unreleased Classic sources; recipes rebound, old rendered drafts retained as earlier builds.')

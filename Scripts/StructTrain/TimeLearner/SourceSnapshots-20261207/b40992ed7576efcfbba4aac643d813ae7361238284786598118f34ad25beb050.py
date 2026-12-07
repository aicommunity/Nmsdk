from pathlib import Path
import os,json,datetime
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');B=R/'Docs/StructTrain/TimeLearner';T=Path(os.environ['TEMP'])
def read(name):
 r=json.loads((T/name).read_bytes());return json.loads(r['stdout'])if isinstance(r,dict)and 'stdout'in r else r
p=B/'GoalProgress-20261130-RsCausal-Traversal.json';v=json.loads(p.read_bytes());v['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();v['corrected_all33_report_archive_readback']=read('tl-cycle-Win8-fixed283-temporal-reader-final-20261130.json');v['current_jobs']['Worker4_all33_temporal_report_reader'].update(corrected_revision_archive_readback_passed=True,Soma_trials=283,LT_trials=283,local_HTML_links_verified=1985,manual_QA_pending=True)
v['shared_published_report_cache']=dict(capacity_preflight=read('tl-cycle-M40-Data2-published-report-cache-capacity-preflight-20261130.json'),first_attempt=read('tl-cycle-M40-temporal-shared-cache-first-attempt-diagnosis-20261130.json'),corrected_dispatch=read('tl-cycle-M40-published-temporal-report-cache-20261130-r2-dispatch-20261130.json'),source_primary_expanded_bytes=877977583,maximum_cache_bytes=1073741824,waits_for_M40_native_resource_release=True,ready=False,cache_relative='cache/timelearner/PublishedTemporalReports-20261130',Soma_LT_trials=[32,283],unique_primary_moved_or_deleted=False)
v['pending'][3]='Corrected283-trial report archive readback passed (5278members,1985links). Finish the bounded shared cache of both published report sets after M40 releases its Native resources; retain the rejected first cache attempt.';p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+chr(10),'utf8')
p=B/'CurrentStatus-20261130.ru.md';s=p.read_text('utf8').replace('''Выявлено взаимодействие частого
переключения путей''','''Выявлено взаимодействие частого переключения путей''',1).replace('''Это пока ограничение проверенного режима, а не доказанная общая ошибка. На .8 идёт новый Classic/Rs C-On,''','''Это пока ограничение проверенного режима, а не доказанная общая ошибка.
На .8 идёт новый Classic/Rs C-On,''',1).replace('''проверки с целью предпоследней; полный набор позиций ещё не пройден. Новые cold Train продолжаются отдельно.''','''проверки с целью предпоследней; полный набор позиций ещё не пройден.
Новые обучения из исходного состояния продолжаются отдельно.''',1).replace('''его отдельное независимое восстановление ещё открыто. Полная визуальная
приёмка ещё открыта.''','''его отдельное восстановление завершено: проверены 5278 файлов,
все 283 набора рисунков сомы/LT и 1985 локальных ссылок. Общий кэш
двух опубликованных галерей подготовлен в очереди disk2tb; он ожидает
освобождения вычислительных ресурсов M40 и пока не объявлен готовым.
Полная визуальная приёмка всех рисунков ещё открыта.''',1);p.write_text(s,'utf8')
p=B/'ExperimentReadiness.ru.md';s=p.read_text('utf8').replace('''> выполняются отдельно, параллельно проверкам их данных. Общего запрета до Exact или 8/8 нет.''','''> выполняются отдельно, параллельно проверкам их данных.
> Общего запрета до Exact или 8/8 нет.''',1);p.write_text(s,'utf8')
print('Updated compact catalogue references; shared cache remains explicitly pending.')

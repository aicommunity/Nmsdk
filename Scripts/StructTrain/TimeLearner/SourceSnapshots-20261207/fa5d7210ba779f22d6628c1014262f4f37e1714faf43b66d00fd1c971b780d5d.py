from pathlib import Path
import json,os,subprocess,datetime
out=Path(os.environ['TEMP']); src=out/'nmsdk-directory-cleanup-20261105-superseded'
def git(*args):return subprocess.check_output(['git',*args],stderr=subprocess.PIPE).decode().strip()
inv=json.loads((src/'inventory.json').read_text(encoding='utf-8'));plan=json.loads((src/'removal-plan.json').read_text(encoding='utf-8'));results=json.loads((src/'removal-results.json').read_text(encoding='utf-8-sig'))
for row in results['results']:
 assert row['removed'] and not Path(row['path']).exists()
 entry=next(p for p in plan['candidates'] if p['path']==row['path'])
 assert git('--git-dir',entry['common_git_dir'],'rev-parse',row['backup_ref'])==row['head']
 assert row['path'].replace('\\','/') not in git('--git-dir',entry['common_git_dir'],'worktree','list','--porcelain')
assert len(results['results'])==21
repo=Path('E:/Science-Repo/nmsdk-integrated-sdk-gate'); docs=repo/'Docs/StructTrain/TimeLearner'
verification={'observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'local Windows working copies only; no server source/runtime changes','baseline_develop':'4f43dbabf0582bd81616592aa107504ba59a3912','superseding_root':'86118630da6fed4763715209e4405980cad59f0d','superseding_pulselib':'12d8c8a41c998ae1516496f716a0ae0f3d312b3e','important':'Superseding integration commits remain pending acceptance; ancestor checks against them do not mean stage or develop acceptance. Temporary inventory field accepted_develop refers to the retained integration tip.','inventory':inv,'preflight':plan,'removal':results,'empty_directories':json.loads((out/'nmsdk-empty-probes-20261105.json').read_text(encoding='utf-8-sig')),'postcheck_all_removed_paths_absent_and_archive_refs_match':True,'archive_duplicate_probe':'Read-only scan stopped without changes; probe-direct/probe-historylogs and all archives retained, duplicate identity not established.','codex_worktrees_kept':{'tl-metrics':'current chat cwd','tl-n1-refine':'modified PulseLib child','tl-positive-n1-calibration':'broken nested Bin git reference; cannot certify clean'},'history_rewritten':False,'force_deletion_used':False,'branches_deleted':False}
(docs/'DirectoryCleanupSecondPassVerification.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(docs/'DirectoryCleanupSecondPass-2026-11-05.ru.md').write_text('''# Дополнительная очистка локальных каталогов Nmsdk 2026-11-05

После предыдущих 74 worktree удалены ещё **21 чистый промежуточный worktree** и **два пустых каталога** `probe-main`/`probe-rootlogs` в `_local_archive_20261017`. Логический объём файлов 21 worktree — **311 815 168 байт (297,37 МиБ)**. Показания свободного места всего E: изменились на 606 945 280 байт; эту разность нельзя целиком приписывать очистке.

## Основание удаления

Оставшиеся каталоги проверены повторно. Для удалённых копий проверены Git-статус, все материализованные файлы с учётом checkout-фильтров, отсутствие посторонних игнорируемых данных, ссылок файловой системы, содержимого вложенных сабмодулей и незавершённых Git-операций. HEAD каждой копии входит в сохраняемую интеграционную ветку: root `86118630da6fed4763715209e4405980cad59f0d` либо PulseLib `12d8c8a41c998ae1516496f716a0ae0f3d312b3e`.

Эти интеграционные версии ещё не приняты в develop. Удаление их чистых промежуточных рабочих копий не означает приёмку кода: исходники и история сохранены в основных хранилищах и текущих интеграционных копиях. Временные поля `accepted_develop` инвентаризации обозначают именно сохраняемый интеграционный HEAD.

Удаление выполнено `git worktree remove` без force. Ветки не удалены. Для каждого HEAD создана дополнительная ссылка `refs/archive/timelearner-cleanup-20261105-superseded/<имя>`. После удаления проверены отсутствие каталога/регистрации и точное совпадение архивной ссылки с исходным HEAD.

## Что сохранено

- Основная пользовательская копия `nmsdk-git`, текущая копия чата, develop-хранилища, `nmsdk-integrated-sdk-gate`, `nmsdk-timelearner-integrated-controller`, `pulselib-lifecycle-shared` и транспортная `nmsdk-storage-recipes`.
- Копии с собственными изменениями или недоказанным включением в сохраняемую историю; в частности `nmsdk-coordinator-visual-acceptance`, `nmsdk-hot-reset`, `nmsdk-candidate-cursor-ab`, `nmsdk-configured-probe`, `pulselib-capacitance-cursors`.
- `nmsdk-archive-precision`: длинный путь не позволил закончить обычную проверку. `nmsdk-build-test-switch`, `nmsdk-script-migration`, `nmsdk-validation-suites`: нарушены ссылки вложенного Bin; чистота не подтверждена.
- `_merge-integration-20261017`, `_timelearner_worktrees/model-owner`, `nmsdk-unused-libs`: прежние причины сохранения остаются; обнаружены изменения либо несовпадение фактического корня.
- Codex worktree `tl-n1-refine` с изменениями PulseLib и `tl-positive-n1-calibration` с нарушенной ссылкой на Bin. `tl-metrics` — текущий каталог чата.
- `nmsdk.old`, резервная копия переписанной истории и архивы. Проверка четырёх извлечённых архивных логов оказалась длительной; чтение остановлено без изменения данных. `probe-direct` и `probe-historylogs` сохранены: их дублирование не доказано.

Серверы, активные сборки, научные результаты, модели и Git-объекты не удалялись. Эта операция не меняет статус этапов рефакторинга.

## Доказательства и восстановление

Полный перечень путей, SHA, причин сохранения, проверок и архивных ссылок: [DirectoryCleanupSecondPassVerification.json](DirectoryCleanupSecondPassVerification.json).

Для восстановления удалённой копии взять `common_git_dir`, `head` и путь из записи и выполнить `git --git-dir <common_git_dir> worktree add --detach <новый_путь> <head>`. Сначала проверить фактический корень; вложенные сабмодули материализуются отдельно.
''',encoding='utf-8')
print(json.dumps({'removed':21,'logical_bytes':sum(r['logical_bytes'] for r in results['results']),'archive_refs_verified':21,'empty_directories':2,'report':str(docs/'DirectoryCleanupSecondPass-2026-11-05.ru.md')}))

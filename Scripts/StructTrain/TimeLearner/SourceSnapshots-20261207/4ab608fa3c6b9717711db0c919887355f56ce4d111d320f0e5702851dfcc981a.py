from pathlib import Path
import json,os,datetime
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner';T=Path(os.environ['TEMP']);p=D/'GoalProgress-20261130-ClosedCadence-COn-Fourth.json';v=json.loads(p.read_bytes());v['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat()
for ip,sha,size in [('12','79fdf341b6c2b1e51feabd8373451a63933b461ddfbf43454f883dbd73d134dc',1837),('17','2b2dcf06e2758a93b06fcd02fb6db95e1446c8678eeac14a6bef380ba05d894d',1870)]:
 v['C_On'][ip]['figures']=dict(execution='completed;8 full Soma/input figures and8 LT trials rendered and archived',catalogue=dict(relative='experiments/2026-11-30/COn-closed-figure-publication-'+ip+'-20261130.json',sha256=sha,size=size),figures_rerun_for_metadata_failure=False,new_native_calls=0,complete_visual_QA=False,shared_cache='/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/COn-closed-figure-publication-17-20261130/index.html'if ip=='17'else None)
v['C_On']['17']['figures']['manual_QA']=[dict(image='con-17-0.png',bytes=116002,sha256='55335d66619475cdd6ca5803cc1d7ee573d6908e0c545154cee131e2ae2f35c1',scope='Only first Soma figure inspected; readable full window and positive response scale, input impulses and LT event visible. Remaining Soma and LT figures still pending.',visually_checked=True)]
v['frozen_33_condition_matrices']['8']['figure_job'].update(id='classic-nsgen-all33-Soma-LT-gallery-win8-20261130-r2',batch_observation_counts=[256,27],execution='new batched attempt dispatched; awaiting terminal',previous_attempt_failure='283 observations exceed renderer maximum256; no model recalculated')
v['failed_attempts_preserved'] += [dict(scope='C-On figure publication12',reason='Worker had no declared disk2tb reservation database; figure rendering completed.',resolution='Published existing complete figures in M40 archive without creating or bypassing a volume ledger.'),dict(scope='C-On figure publication17',reason='Immediate metadata identity read of a newly copied CIFS cache file was unstable.',resolution='New publication checked already rendered image hashes, archived them and verified new cache copies against known source SHA through bounded settled reads. No Native or figure rerun.'),dict(scope='Win8 full33-condition gallery',reason='283 exceeds production renderer limit256.',resolution='Fresh attempt predeclares two batches256 cadence observations and27 new-foil observations; full condition set retained.')]
v['pending']=[x.replace('figure generation and visual review.','complete visual review of the now rendered figures.')for x in v['pending']];p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
p=D/'CurrentStatus-20261130.ru.md';s=p.read_text('utf8');needle='Независимые чтения архивов C-On и четвёртого импульса, новые галереи\nи оставшиеся режимы открыты.';assert needle in s;s=s.replace(needle,'''Графики Soma с реальными входами и LT всех8 проб обоих C-On вариантов
построены и архивированы; первый Soma-график Branch проверен визуально.
Полная визуальная приёмка ещё открыта. Галерея283 проб базовой Classic
строится партиями256+27 согласно действующему пределу renderer.
Независимые чтения архивов C-On и четвёртого импульса и оставшиеся режимы
открыты.''');p.write_text(s,'utf8')
p=D/'CapacitanceModeAdmission-20261130.ru.md';p.write_text(p.read_text('utf8')+'''
Графики фактического frozen Test обоих C-On вариантов построены для всех8
паттернов: участки сомы с реальными входами, LT potential/threshold и события.
Полные комплекты сохранены во внешнем архиве как
`COn-closed-figure-publication-12-20261130.json` и
`COn-closed-figure-publication-17-20261130.json`. Архивный SHA указан
в реестре выше. Branch-кэш доступен на disk2tb в
`cache/timelearner/COn-closed-figure-publication-17-20261130/index.html`.
Просмотрен только первый Soma-график Branch; полная визуальная приёмка
и независимое чтение этих архивов ещё не завершены.
''','utf8')
print('Updated figure provenance; no images or primary data staged.')

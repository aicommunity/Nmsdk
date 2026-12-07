from pathlib import Path
import json,os,datetime
Q=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-03-core12-gen4-selected-qa-r2');p=Q/'source.json';d=json.loads(p.read_bytes());old=json.loads(Path('E:/Science-Repo/TimeLearner-Documents/2026-12-03-core12-gen4-selected-qa-a1/sources.json').read_bytes());r=next(r for r in old['selected']if r['case_id']=='Classic-Rs-Gen'and r['channel']=='lt_potential');assert d['record']['source_observation']==r['source_observation']and d['record']['model_revision']==r['model_revision']and d['record']['data_rescaled']is False;d.update(visually_reviewed=True,vertical_label_fully_visible=True,all_ticks_and_heading_readable=True,source_observation_and_model_unchanged=True,all_gallery_images_reviewed=False);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner');p=D/'Core12GalleryDeclaration-20261203.json';g=json.loads(p.read_bytes());g['renderer_layout_correction_pending_server_visual_validation']=False;g['layout_correction_visual_acceptance']={'local_source':str(p),'reviewed_image':str(Q/'Classic-Rs-Gen-lt-target-positive-full.png'),'model_revision':d['record']['model_revision'],'observation':d['record']['source_observation'],'axis_label_fully_visible':True,'all_gallery_images_reviewed':False};p.write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\n','utf8')
p=D/'RetainedFast3TwoRecognitionDeclared-20261203.json';f=json.loads(p.read_bytes());T=Path(os.environ['TEMP']).resolve();readback=json.loads((T/'tl-accepted-completion-current-8-20261203.json').read_bytes());f['last_readback']=readback;f['new_Classic_confirmation_target']=json.loads((T/'tl-Fast3-Classic2k-confirmation-target-timing-20261203.json').read_bytes());f['current_scientific_verdict']=None;f['recognition_not_yet_complete']=True;p.write_text(json.dumps(f,ensure_ascii=False,indent=2)+'\n','utf8')
p=D/'RetainedFast3TwoRecognitionDeclared-20261203.ru.md';s=p.read_text('utf8');s+='''

Обновление03.12,03:38 МСК: Classic завершил настоящее подтверждение
порога0,019413808808118632:1 TP/1 FP/0 FN/6 TN. Полное валидное
целевое наблюдение содержит один спайк в0,493с при последнем входе0,490с,
то есть через3мс. Новый revision после выбора порога —
`3d1971db607f369de64a887f91a53342c6a5da8dc6c4692810b3366770d340ac`.
Это подтверждение Same-Matrix, отдельный Test ещё рассчитывается.
Branch завершил отдельный Test с1 TP/6 FP/0 FN/1 TN, теми же моделью
и порогом, что в подтверждении. Первичный архив, независимый читатель
и рисунки этого двухмодельного блока ещё не приняты. Исходы Train
остаются BudgetExhausted, структура Branch —исходной L1/1/1/1.
''';p.write_text(s,'utf8')
p=D/'AcceptedCompletionOrderProgress-20261202.json';g=json.loads(p.read_bytes());g['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();g['scientific_jobs']['Jump12'].update(raw_trials=470,last_observation='2026-12-03T00:38:25Z');g['scientific_jobs']['Worker4'].update(completed_cases=15,last_observation='2026-12-03T00:38:27Z');g['scientific_jobs']['Win8']['completed_phases']={k:{'counts':v['terminal']['counts'],'effective_threshold':v['terminal']['effective_threshold'],'terminal':v['record']}for k,v in readback['phase_results'].items()};g['scientific_jobs']['Win8']['last_observation']=readback['UTC'];g['completed_now'].append('core12 initial four Gen galleries published and eight target images inspected; one axis-label crop corrected and affected image visually verified on server-generated rerender');p.write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\n','utf8')
print('Recorded server visual acceptance and real Fast3 confirmation; final Test still pending.')

from pathlib import Path
import json,os,ast
D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner');Q=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-03-core12-gen4-selected-qa-a1');p=Q/'sources.json';s=json.loads(p.read_bytes())
for r in s['selected']:
 r['visually_reviewed']=True;r['axis_label_clipped']=(r['case_id']=='Classic-Rs-Gen'and r['channel']=='lt_potential');r['actual_input_and_output_timing_visually_consistent']=True
s.update(all_images_visually_reviewed=True,selected_targets_only=True,selected_target_PNGs=8,all_gallery_images_reviewed=False,layout_defect_found=True,layout_defect='Classic-Rs Gen LT positive-full: vertical label extends beyond fixed export canvas')
p.write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n','utf8')
p=D/'Core12GalleryDeclaration-20261203.json';d=json.loads(p.read_bytes());d['selected_initial_QA']={'directory':str(Q),'PNGs_reviewed':8,'targets_only':True,'all_gallery_images_reviewed':False,'layout_pass':False,'defect':'cropped vertical LT label in Classic-Rs Gen positive-full','scientific_observations_and_metrics_unchanged':True};d['renderer_layout_correction_pending_server_visual_validation']=True;p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
ast.parse(Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Scripts/StructTrain/TimeLearner/publications/plot_algorithm_trials.py').read_text('utf8'))
print('Eight selected target images inspected; one layout defect recorded; data unchanged.')

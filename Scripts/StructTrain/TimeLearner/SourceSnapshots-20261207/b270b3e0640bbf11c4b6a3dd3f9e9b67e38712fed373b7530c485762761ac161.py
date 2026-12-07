from pathlib import Path
import os,sys,json,ast,hashlib,re
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
old=T/'Worker4-inhibition-NextRs-SegEINs-independent40-gallery80-20261203-r3-controls'
q=json.loads((old/'request.json').read_bytes());w=(old/'worker.py').read_text('utf8')
arc=json.loads((T/'tl-user-plan-status-14-20261203.json').read_bytes())['win14-inhibition-classicrs-segei-complete-primary-20261203-r1']['terminal.json']
assert arc['execution']=='completed'
job='Worker4-ClassicRs-SegEI-independent24-gallery48-20261203-r2';D=T/(job+'-controls');D.mkdir()
w=re.sub(r'\b40\b','24',w);w=re.sub(r'\b80\b','48',w);w=re.sub(r'\b2438\b','948',w)
w=w.replace("len(plan['cases'])==5","len(plan['cases'])==3").replace("len(prepared['cases'])==5","len(prepared['cases'])==3")
needle="title='Branch · '+norm"
assert w.count(needle)==1
w=w.replace(needle,"title=('Classic'if case.startswith('Classic-')else'Branch')+' · '+norm")
start=w.index(" (P/'index.html').write_text(");end=w.index(" write(P/'summary.json',",start)
w=w[:start]+" (P/'index.html').write_text('<!doctype html><html lang=\"ru\"><meta charset=\"utf-8\"><title>Classic Rs SegEI</title><h1>Classic: настройка сопротивлений, SegEI</h1><p>Все24 реакции: исходный порог, реальное подтверждение выбранного порога и отдельный Test. В Test1 TP,3 FP,0 FN,4 TN. Порог подобран по той же матрице; независимая выборка этим не подтверждается. Исходный Train остановлен с InvalidObservation. Сброс перед каждой пробой; полное окно2с. Временная оценка целевого выхода проверяется по первичным timestamps; видимые вершины участков сомы не заменяют фактический сигнал решения LT. Показаны все участки сомы, входы, LT-потенциал, порог и события.</p><a href=\"soma/index.html\">Участки сомы</a><a href=\"lt_potential/index.html\">Сигнал решения LT</a></html>','utf8')\n"+w[end:]
w=w.replace('timelearner_inhibition_three_models_independent40_gallery80','timelearner_ClassicRs_SegEI_independent24_gallery48')
ast.parse(w,feature_version=(3,10));assert 'sha240'not in w
rec=dict(arc['catalogue']);rec['path']='/mnt/disk4tb/Nmsdk-StructTrainExpArchive/experiments/2026-12-03/Win14-inhibition-ClassicRs-SegEI-complete-primary-20261203.json'
q.update(job_id=job,unit='tl-'+job,kind='timelearner_ClassicRs_SegEI_independent24_gallery48',catalogues=[dict(worker='Win14',record=rec,members=948,case_ids=['Classic-Rs-Gen-segment_ei'])],expected_restored_members=948,expected_observations=24,expected_figure_sets=48,worker_sha256=hashlib.sha256(w.encode()).hexdigest())
q.pop('preserved_preparation_refusals',None);q.pop('preserved_preparation_refusal',None);q.pop('presentation_ids_preflight',None)
q['preserved_local_preparation_refusal']='r1: catalogue reference key assumed named_catalogue; actual Windows archive terminal uses catalogue. Refused before control commit, remote dispatch, restoration or Native.'
(D/'worker.py').write_bytes(w.encode());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
r=control_dispatch('4',q['base'],job,D,memory=8*1024**3,wall=18600)
(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))

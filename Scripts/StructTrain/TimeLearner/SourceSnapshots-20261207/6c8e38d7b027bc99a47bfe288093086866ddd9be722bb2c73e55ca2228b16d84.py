from pathlib import Path
import os,sys,json,ast,hashlib,re
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
old=T/'Worker4-inhibition-NextRs-SegEINs-independent40-gallery80-20261203-r3-controls';q=json.loads((old/'request.json').read_bytes())
job='Worker4-inhibition-PreinhNs-SegEIRs-independent32-gallery64-20261203-r1';D=T/(job+'-controls');D.mkdir();catalogues=[]
for ip,case in [('14','Branch-Ns-Preinh2_5-both'),('8','Branch-Rs-Gen-segment_ei')]:
 ar=json.loads((T/('tl-accepted-order-archive-'+ip+'-20261203.json')).read_bytes())['archive_terminal'];assert ar['execution']=='completed'and ar['validity']=='valid';rec=ar['catalogue'];leaf=Path(rec['path']).name
 catalogues.append(dict(worker='Win'+ip,record=dict(path=q['archive']+'/experiments/2026-12-03/'+leaf,size=rec['size'],sha256=rec['sha256']),members=ar['members'],case_ids=[case]))
members=sum(x['members']for x in catalogues)
w=(old/'worker.py').read_text('utf8');w=re.sub(r'\b40\b','32',w);w=re.sub(r'\b80\b','64',w);w=re.sub(r'\b2438\b',str(members),w);w=w.replace("len(plan['cases'])==5","len(plan['cases'])==4").replace("len(prepared['cases'])==5","len(prepared['cases'])==4")
needle="norm='Ns'if'-Ns-'in case else'Rs';mode='NextSeg'if'next_segment'in case else'SegEI'";assert w.count(needle)==1
w=w.replace(needle,"norm='Ns'if'-Ns-'in case else'Rs';mode='NextSeg + SegEI'if case.endswith('-both')else'SegEI';profile='Preinh2,5'if'-Preinh2_5-'in case else'Gen'")
needle="title='Branch · '+norm+' · Gen · '+mode";assert w.count(needle)==1;w=w.replace(needle,"title='Branch · '+norm+' · '+profile+' · '+mode")
start=w.index(" (P/'index.html').write_text(");end=w.index(" write(P/'summary.json',",start)
w=w[:start]+" (P/'index.html').write_text('<!doctype html><html lang=\"ru\"><meta charset=\"utf-8\"><title>Branch: PSI и SegEI</title><h1>Branch: PSI и SegEI</h1><p>Все32 наблюдения: Branch/Ns/Preinh2,5/Both и Branch/Rs/Gen/SegEI. Обе модели NonSeparable и молчат при пороге100:0 TP,0 FP,1 FN,7 TN в отдельных Test. Исходные Train остановлены с invalid_observation. Сброс перед каждой пробой; полное двухсекундное окно. Реальные входы, все участки сомы, LT-потенциал, порог и события показаны без нового Native.</p><a href=\"soma/index.html\">Участки сомы и входы</a><a href=\"lt_potential/index.html\">LT-потенциал и события</a></html>','utf8')\n"+w[end:]
w=w.replace('timelearner_inhibition_three_models_independent40_gallery80','timelearner_inhibition_two_models_independent32_gallery64')
assert 'sha240' not in w and ".replace('_','-').lower()"in w;ast.parse(w,feature_version=(3,10))
q.update(job_id=job,unit='tl-'+job,kind='timelearner_closed_inhibition32_independent_reader_and_gallery',catalogues=catalogues,expected_restored_members=members,expected_observations=32,expected_figure_sets=64,worker_sha256=hashlib.sha256(w.encode()).hexdigest())
q.pop('preserved_preparation_refusals',None);q.pop('presentation_ids_preflight',None)
(D/'worker.py').write_bytes(w.encode());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('4',q['base'],job,D,memory=8*1024**3,wall=18600)
(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(dict(dispatch=r,expected_members=members,observations=32)))

from pathlib import Path
import os,sys,json,ast,hashlib,re
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
old=T/'Worker4-inhibition-NextRs-SegEINs-independent40-gallery80-20261203-r3-controls';q=json.loads((old/'request.json').read_bytes());w=(old/'worker.py').read_text('utf8');job='Worker4-ClassicNs-Both-independent16-gallery32-20261203-r1';D=T/(job+'-controls');D.mkdir()
arc=json.loads((T/'tl-Elder-ClassicNs-recognition-primary-r4-result-20261203.json').read_bytes())['terminal.json'];assert arc['execution']=='completed'and arc['validity']=='valid_closed_composite_primary'
start=w.index(" plan=dict(kind='timelearner_closed_physical_gallery_plan'");end=w.index(" write(O/'gallery-plan.json',plan)",start)
block=r''' plan=dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=[])
 expected={};thresholds={};catalogues=[]
 spec=q['catalogues'][0];path=Path(spec['record']['path']);require(file_record(path)==spec['record'],'ClassicNs_catalogue_changed');cat=load(path)
 require(cat['kind']=='timelearner_closed_linux_recognition_composite_primary'and cat['actual_recognition_observations']==16 and len(cat['source_cases'])==1,'ClassicNs_composite_source')
 source_Train=cat['parts']['source_Train'];require(source_Train['members']==654,'ClassicNs_original_Train_part');resolve(source_Train['catalogue'],AR,data_root=D)
 for ref in source_Train['objects'].values():resolve(ref,AR,data_root=D)
 part=cat['parts']['recognition'];require(part['members']==154,'ClassicNs_new_part_inventory');packet=O/'recognition-package';packet.mkdir();bundle_ref=part['objects']['bundle.json'];primary_ref=part['objects']['primary.tar.xz'];shutil.copyfile(resolve(bundle_ref,AR,data_root=D),packet/'bundle.json');write(packet/'primary.tar.xz.archive.json',primary_ref)
 restored=O/'recognition-restored';receipt=restore_native_bundle(packet/'bundle.json',restored,compatibility='retain-regular-glog-aliases-v1');write(O/'recognition-restoration.json',receipt);require(len(load(packet/'bundle.json')['members'])==154,'ClassicNs_actual_restored_inventory')
 source=cat['source_cases'][0];term=source['recognition'];require(source['case_id']=='Classic-Ns-Gen-both'and source['source_training_outcome']=='invalid_observation'and source['completed_boundary']is False and term['execution']=='completed'and term['all_owned_Native_groups_closed'],'ClassicNs_original_outcomes')
 original_outcomes={'Classic-Ns-Gen-both':'invalid_observation'}
 for phase,key in [('baseline','baseline'),('frozen-test','Test')]:
  result=term[key];require(result['complete_observations']==8 and result['frozen_model_verified'],'ClassicNs_complete_phase');prefix='recognition/'+phase+'/native';identity='classic-ns-gen-both-'+phase;require((restored/prefix).is_dir(),'ClassicNs_native_primary_prefix');expected[identity]=result;thresholds[identity]=result['effective_threshold']
  plan['cases'].append(dict(id=identity,scale_group=identity,title_mode='pattern',context_title='Classic · Ns · Gen · NextSeg + SegEI · '+phase+' · Same-Matrix; остановленное обучение',native_directory=str(restored/prefix),bundle=file_record(packet/'bundle.json'),primary=primary_ref,primary_member_prefix=prefix,source_catalog=dict(relative_path=path.relative_to(AR).as_posix(),bytes=spec['record']['size'],sha256=spec['record']['sha256'])))
 catalogues.append(dict(record=spec['record'],bundle=bundle_ref,primary=primary_ref,source_Train_part=source_Train));restored_count=154;guard()
 require(len(plan['cases'])==2,'ClassicNs_exact_two_phases')
'''
w=w[:start]+block+w[end:];w=re.sub(r'\b40\b','16',w);w=re.sub(r'\b80\b','32',w);w=re.sub(r'\b2438\b','154',w);w=w.replace("len(prepared['cases'])==5","len(prepared['cases'])==2")
start=w.index(" (P/'index.html').write_text(");end=w.index(" write(P/'summary.json',",start)
w=w[:start]+" (P/'index.html').write_text('<!doctype html><html lang=\"ru\"><meta charset=\"utf-8\"><title>Classic Ns Gen Both</title><h1>Classic: настройка числа синапсов, два механизма торможения</h1><p>Все16 реакций baseline и отдельного Test. Модель NonSeparable и молчит при пороге100:0 TP,0 FP,1 FN,7 TN. Исходное обучение InvalidObservation. Сброс перед каждой пробой; полное окно2с. Первичный Train654 файлов уже проверен независимо и повторно не рассчитывается. Здесь восстановлены154 новых файла распознавания с настоящим импортом модели и управляющими Git-комплектами. Показаны все участки сомы и фактический сигнал решения с входами и порогом.</p><a href=\"soma/index.html\">Участки сомы</a><a href=\"lt_potential/index.html\">Сигнал решения LT</a></html>','utf8')\n"+w[end:]
w=w.replace('timelearner_inhibition_three_models_independent40_gallery80','timelearner_ClassicNs_Both_independent16_gallery32');ast.parse(w,feature_version=(3,10));assert 'sha240'not in w
q.update(job_id=job,unit='tl-'+job,kind='timelearner_ClassicNs_Both_independent16_gallery32',catalogues=[dict(worker='M40',record=arc['named_catalogue'],members=154,case_ids=['Classic-Ns-Gen-both'])],expected_restored_members=154,expected_observations=16,expected_figure_sets=32,worker_sha256=hashlib.sha256(w.encode()).hexdigest());q.pop('preserved_preparation_refusals',None);q.pop('presentation_ids_preflight',None)
(D/'worker.py').write_bytes(w.encode());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('4',q['base'],job,D,memory=8*1024**3,wall=18600);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))

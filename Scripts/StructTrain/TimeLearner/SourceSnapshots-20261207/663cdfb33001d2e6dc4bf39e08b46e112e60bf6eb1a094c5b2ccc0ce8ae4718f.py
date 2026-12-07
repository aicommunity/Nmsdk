from pathlib import Path
import datetime,json,os
T=Path(os.environ['TEMP']).resolve();D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner')
def load(p):return json.loads(Path(p).read_bytes())
def save(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
measure=load(T/'tl-parallel-capacity-1638-20261202.json')
assert len(measure)==6 and all(r['access']=='ok'for r in measure)
fleet=load(T/'tl-fleet-further-parallel-20261201-a1.json')
context=load(T/'tl-parallel-finish-context-20261202.json')
assert context[0]['name']=='M40'and context[1]['name']=='Jump12'
proof=context[0]['result']['jobs'];render=proof[0]['terminal.json'];publication=proof[1]['terminal.json']
assert render['value']['execution']==publication['value']['execution']=='completed'
assert render['value']['soma_figures']==render['value']['LT_figures']==256
assert publication['value']['source_terminal']==render['file']
assert publication['value']['source_figure_count']==dict(soma=256,LT=256)
q=load(T/'tl-M40-Rs-long16-gallery-dispatch-20261202.json')
decision=load(D/'ParallelismDecision-20261202.json')
decision['follow_up_20261202_1638UTC']=dict(
 scope='Read-only resource measurements; live request capacities unchanged. New M40 job renders completed trials only.',
 measurements=measure,fleet=fleet,actual_registry_state=context,
 next_frozen_concurrency=dict(Elder=2,M40=4,Win14=4,Win8=6,Jump12=7,Worker4=2),
 concurrency_numbers_are_conditional_next_batches_not_live_or_new_acceptance=True,
 role_limits=dict(M40=dict(controller_GiB=4,per_case_Python_GiB=4,per_case_Native_GiB=2,Main_capacity_GiB=32,
   four_total_GiB=28,five_total_GiB=34),Windows=dict(controller_GiB=2,per_case_including_Native_GiB=2.5,host_spare_GiB=3,
   required_available_for_seven_GiB=22.5),Jump12=dict(current_Train_total_GiB=14,Main_capacity_GiB=16,
   current_Main_slots=1,next_small_Test_controller_GiB=2,next_small_Test_per_case_GiB=2)),
 current_Train_not_proven_export_peak=True,IO_sample_is_not_full_fleet_stress_test=True,
 retained_disk_example=dict(conditions=1000,model_hz=2000,GiB_range=[350,440],excludes_temp_restoration_figures=True),
 next_M40_preparation=q,new_Native_calls=0,scientific_verdict=None)
save(D/'ParallelismDecision-20261202.json',decision)
gallery=load(D/'LocalGalleryVolume-20261202.json');gallery['completion_20261202_1640UTC']=dict(
 render=render,publication=publication,next_Rs_long16_gallery=q,
 visually_reviewed=False,new_Native_calls=0)
save(D/'LocalGalleryVolume-20261202.json',gallery)
ns=load(D/'ClassicNs32IndependentReader-20261202.json');ns['gallery_completion_20261202_1640UTC']=dict(
 render=render,publication=publication,visually_reviewed=False,new_Native_calls=0)
save(D/'ClassicNs32IndependentReader-20261202.json',ns)
for name in ('ParallelismDecision-20261202.json','LocalGalleryVolume-20261202.json','ClassicNs32IndependentReader-20261202.json'):
 load(D/name)
print(json.dumps(dict(metadata_files=3,measured_workers=6,completed_Ns32_figures=512,new_M40_job=q['request']['job_id'],new_Native_calls=0)))

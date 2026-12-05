"""Check every original case and publish 250 exact execution declarations."""
import argparse,hashlib,importlib.util,json,os,socket,subprocess,sys,traceback
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import peer_main_evaluation as p
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
def read(path):return json.loads(Path(path).read_bytes())
def write(path,value):
    with Path(path).open('x',encoding='utf-8',newline='\n')as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--producer-root',required=True);parser.add_argument('--output',type=Path,required=True);a=parser.parse_args()
    p.need(os.name=='nt'and socket.gethostname().upper()=='AQUA3060','source_authority');sys.path.insert(0,str(SDK));os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner.main_evaluation_claim import primary_identity
    out=a.output.resolve();p.need(out.is_relative_to(CTL)and not out.exists(),'fresh_source_preparation');out.mkdir()
    result=dict(kind='axone_peer_main_first_execution_source_preparation',complete=False,models_executed=False,
        scientific_execution_authorized=False,claims_created=False,compiled_root_commit=p.ROOT,producer_root_commit=a.producer_root)
    def save():(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    save()
    try:
        before=source_closure(SDK);p.need(before['root']['head']==p.ROOT and all(v['status']==''for v in before.values()),'actual_compiled_source')
        names=('peer_main_evaluation.py','Prepare-Server15UnstartedMainSource.py','test_peer_main_evaluation.py')
        for name in names:
            raw=Path(__file__).with_name(name).read_bytes().replace(b'\r\n',b'\n')
            published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner',
                'show',a.producer_root+':Scripts/StructTrain/AxoneTimeLearner/'+name],creationflags=0x08000000)
            p.need(raw==published,'published_source')
        planpath=SDK/(p.BASE+'P6/main-matrix-26x10-v1/plan.json');original=read(planpath)
        reviewpath=CTL/'main-p6-timeout-technical-review-225-01/technical-review.json';review=read(reviewpath);plan=p.declaration(original,review)
        legacy=read(CTL/'main-p6-remaining-211-01/result.json')
        p.need(legacy['finished']is True and legacy['complete']is False and legacy['completed_groups']==0 and legacy['batches']==[],'legacy_no_unstarted_dispatch')
        # This source preparation asserts no kernel handoff and creates no claims.
        prefix=p.BASE+'execution/peer-main-first-execution-v1/'
        generated=out/'generated';base=generated/prefix;base.mkdir(parents=True)
        selector=read(SDK/(p.BASE+'P6/main-axone-evaluation-index.json'));allids=sorted(selector['configurations'])
        p.need(len(allids)==260 and allids==[i for g in original['groups']for i in g['condition_ids']],'actual_selector_order')
        configs=[];summaries=[]
        for group in plan['groups']:
            for case in group['condition_ids']:
                ordinal=allids.index(case);record=selector['configurations'][case];raw=(SDK/record['workspace_path']).read_bytes()
                p.need(p.reference_record(raw,record['workspace_path'])==record,'actual_condition_record');config=json.loads(raw)
                key,_=primary_identity(case,config['training_binding']);claim=CTL/'main-evaluation-claims-v1'/key
                outputs=[DATA/'NativeChecks'/f'ae-{r}-{ordinal:03d}-01'for r in('0e7b1271','0af2f8e0','b80d969b')]
                outputs.append(DATA/'NativeChecks'/p.label(ordinal))
                state=dict(permanent_claim_exists=claim.exists(),native_output_exists=any(v.exists()for v in outputs),execution_receipt_exists=(claim/'first-cpp-execution.json').exists())
                value=p.condition(config,record,group,ordinal,review,plan['original_first_group_excluded'],state)
                p.condition_valid(value,config,record,group,ordinal,review,plan['original_first_group_excluded'])
                name=case+'.json';write(base/name,value);configs.append(p.reference_record((base/name).read_bytes(),prefix+name))
                summaries.append(dict(case_id=case,ordinal=ordinal,group_ordinal=group['ordinal'],frequency_hz=value['frequency_hz'],
                    source_state=value['training_binding']['training_state'],parent_provenance=value['training_binding'].get('provenance_kind','direct_training_v1'),
                    original_wall_seconds=value['original_execution_limits']['maximum_wall_seconds'],new_wall_seconds=value['execution_limits']['maximum_wall_seconds']))
        plan.update(original_plan_record=p.reference_record(planpath.read_bytes(),planpath.relative_to(SDK).as_posix()),
            technical_review_record=dict(path=str(reviewpath),bytes=reviewpath.stat().st_size,sha256=hashlib.sha256(reviewpath.read_bytes()).hexdigest()),
            configurations=configs)
        write(base/'plan.json',plan);write(out/'case-inventory.json',summaries)
        p.need(len(configs)==250 and source_closure(SDK)==before,'exact_complete_generation')
        result.update(complete=True,generated_conditions=250,generated_groups=25,source_unchanged=True,generated_directory=str(base),
            maximum_wall_seconds=86400,training_and_calibration_budgets_unchanged=True,remaining_250_confirmed_unclaimed=True,
            legacy_kernel_handoff_verified=False,numerical_runtime_admission_verified=False)
    except Exception:result['error']=traceback.format_exc()
    save();return 0 if result['complete']else 1

if __name__=='__main__':raise SystemExit(main())

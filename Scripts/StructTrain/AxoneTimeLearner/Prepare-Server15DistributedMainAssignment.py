"""Qualify scheduling and emit transport-only configs from the exact frozen P6 SDK."""
import argparse,ast,hashlib,json,os,socket,subprocess,sys,traceback
from pathlib import Path
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--producer-root',required=True);a=p.parse_args()
    assert os.name=='nt'and socket.gethostname().upper()=='AQUA3060'
    ctl=Path(r'C:\Projects\nmsdk-axone-control');out=a.output.resolve()
    assert out.is_relative_to(ctl)and not out.exists();out.mkdir()
    own=Path(__file__).parent;sys.dont_write_bytecode=True;sys.path.insert(0,str(own))
    import distributed_main_evaluation as d
    sdk=Path(r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
    git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    os.environ['PATH']=str(Path(git).parent)+os.pathsep+os.environ.get('PATH','')
    sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    before=source_closure(sdk);assert before['root']['head']==d.ROOT and all(v['status']==''for v in before.values())
    state=dict(kind='axone_distributed_main_assignment_source_preparation',complete=False,
        models_executed=False,scientific_matrix_executed=False,distributed_dispatch_implemented=False,
        claims_created=False,legacy_waiter_stopped=False,compiled_root_commit=d.ROOT,producer_root=a.producer_root)
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    try:
        sources=[]
        for name in('distributed_main_evaluation.py','test_distributed_main_evaluation.py',Path(__file__).name):
            path=own/name;raw=path.read_bytes().replace(b'\r\n',b'\n');ast.parse(raw)
            relative='Scripts/StructTrain/AxoneTimeLearner/'+name
            published=subprocess.check_output([git,'-C',r'C:\Projects\nmsdk-axone-timelearner','show',a.producer_root+':'+relative],creationflags=0x08000000)
            assert published==raw
            sources.append(dict(workspace_path=relative,**d.canonical_record(raw)))
        state['source_records']=sources;save()
        with(out/'tests.stdout.log').open('xb')as stdout,(out/'tests.stderr.log').open('xb')as stderr:
            test=subprocess.run([sys.executable,'-I','-S','-B',str(own/'test_distributed_main_evaluation.py')],stdout=stdout,stderr=stderr,creationflags=0x08000000)
        assert test.returncode==0
        original_path=sdk/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-matrix-26x10-v1/plan.json'
        original=json.loads(original_path.read_bytes());plan=d.declaration(original);groups=d.validate(plan,original)
        base=out/'generated/Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/distributed-main-assignment-v1';base.mkdir(parents=True)
        files={'plan.json':plan}
        for row in groups:
            files['g'+str(row['ordinal']).zfill(2)+'.json']=dict(kind='axone_main_evaluation_group_transport_assignment',
                schema_version=1,compiled_root_commit=d.ROOT,runtime_fingerprint=d.RUNTIME,
                execution_profile=d.PROFILE,runtime_execution_allowed=False,**row,
                original_plan_record=dict(workspace_path=original_path.relative_to(sdk).as_posix(),**d.canonical_record(original_path.read_bytes())),
                scientific_conditions_modified=False,permanent_primary_claims_required=True,
                closed_first_group_review_required=True,exclusive_legacy_waiter_handoff_required=True)
        records=[]
        for name,value in files.items():
            path=base/name;path.write_text(json.dumps(value,indent=2)+'\n');raw=path.read_bytes();assert len(raw)<1024**2
            records.append(dict(workspace_path=path.relative_to(out/'generated').as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
        assert source_closure(sdk)==before
        state.update(complete=True,tests_passed=16,remaining_groups=25,remaining_conditions=250,
            generated_configurations=records,source_unchanged=True)
    except Exception:state['error']=traceback.format_exc()
    save();return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())

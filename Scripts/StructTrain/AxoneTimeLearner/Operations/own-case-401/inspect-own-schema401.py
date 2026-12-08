"""Inspect retained schema differences only; no model, compiler or test replay."""
import os
from pathlib import Path
import socket
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'own-schema401-source-01'
OUT=D/'Reviews/own-schema401-01'
OWNER=C/'own-schema401-owner-01'
sys.path[:0]=[str(OWN),str(SDK)]
from native_test_extension import read,record,save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def natural(j):
    return j['execution']=='completed' and j['validity']=='valid' and j['returncode']==0 and j['all_processes_closed'] and not j['descendants_terminated']


def differences(left,right,path=()):
    if type(left) is not type(right):
        yield dict(path=list(path),before_type=type(left).__name__,after_type=type(right).__name__)
    elif isinstance(left,dict):
        for key in sorted(left.keys()|right.keys()):
            if key not in left or key not in right:
                yield dict(path=list(path+(key,)),present_before=key in left,present_after=key in right)
            else:
                yield from differences(left[key],right[key],path+(key,))
    elif isinstance(left,list):
        if len(left)!=len(right):
            yield dict(path=list(path),before_count=len(left),after_count=len(right))
        else:
            for index,(a,b) in enumerate(zip(left,right)):
                yield from differences(a,b,path+(index,))
    elif left!=right:
        def small(value):
            if isinstance(value,str) and len(value)>160:return dict(length=len(value),prefix=value[:120])
            return value
        yield dict(path=list(path),before=small(left),after=small(right))


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(complete=False,models_executed=False,old_native_repeated=False)
    try:
        policy=read(OWN/'protocol.json')
        assert policy['kind']=='axone_retained_own_schema_inspection' and policy['models_allowed'] is False
        inputs={}
        for row in policy['inputs']:
            assert record(row['path'])=={k:row[k] for k in ('bytes','sha256')}
            inputs[row['name']]=read(row['path'],4*1024**2)
        joint=inputs['interleaved_joint0.json']
        comparisons=[]
        for i in range(2):
            window=inputs['interleaved_window'+str(i)+'.json']
            diff=list(differences(window['receiver_model_identity']['model'],joint['receivers'][i]['model_before']['model']))
            comparisons.append(dict(receiver=joint['receivers'][i]['id'],differences=diff[:40],
                                    difference_count=len(diff),all_differences_included=len(diff)<=40,
                                    training_paths=window['identity']['paths']))
        assert all(record(row['path'])=={k:row[k] for k in ('bytes','sha256')} for row in policy['inputs'])
        save(OUT/'schema.json',dict(comparisons=comparisons,joint_bindings=joint['bindings'],
            joint_stimulus=joint['stimulus'],joint_tree_keys=list(joint['tree_before']),
            raw_inputs_unchanged=True,models_executed=False,old_native_outcome_not_reassessed=True))
        state.update(complete=True,schema=dict(path=str(OUT/'schema.json'),**record(OUT/'schema.json')),
                     original_negative_readiness21_preserved=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]
    own=read(OWN/'source.json')
    assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],
                         output=C/'own-schema401-job-01',memory_bytes=512*1024**2,
                         maximum_processes=16,maximum_wall_seconds=600) as owned:
            job=owned.wait()
        state['owned_job']=job
        if (OUT/'verification.json').is_file():
            state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete']=natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())

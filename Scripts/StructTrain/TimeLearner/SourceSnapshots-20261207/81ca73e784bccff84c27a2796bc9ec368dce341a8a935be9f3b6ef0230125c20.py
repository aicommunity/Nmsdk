from pathlib import Path
import ast,json,hashlib,os,sys,shutil,subprocess
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');P=Path('E:/Science-Repo/pulselib-physical-before-history');sys.path.insert(0,str(R));sys.path.insert(0,str(T))
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
from tl_remote_api_20261130 import control_dispatch
old=T/'Jump12-physical-before-history-native10-20261202-r2-controls';job='Jump12-physical-before-history-native10-20261202-r3';D=T/(job+'-controls');assert not D.exists();shutil.copytree(old,D,ignore=shutil.ignore_patterns('.git','*.pack'))
q=json.loads((D/'request.json').read_bytes());q.update(job_id=job,unit='timelearner-'+job,predecessor_output='/home/user/Nmsdk-experiments/readbacks/Jump12-physical-before-history-native10-20261202-r2',predecessor_unit='timelearner-Jump12-physical-before-history-native10-20261202-r2.service',predecessor_invocation_id='0eb7abdfad824096981d11adb9969c10')
variant=q['variants']['snapshot'];variant.update(source='/home/user/Nmsdk-operators/physical-before-history-r3-20261202',build='/home/user/Nmsdk-builds/'+job+'/snapshot/build',runtime='/home/user/Nmsdk-builds/'+job+'/snapshot/runtime')
root=subprocess.check_output(['git','-C',str(R),'rev-parse','codex/timelearner-physical-before-history-sdk-20261202'],text=True).strip();pulse=subprocess.check_output(['git','-C',str(P),'rev-parse','HEAD'],text=True).strip();variant.update(root_commit=root,pulse_commit=pulse)
receipts=[]
for repo,rev,name in [(R,root,'root'),(P,pulse,'pulse')]:
 template=json.loads((old/(name+'-projection.json')).read_bytes());projection=build_projection(repo,rev,template['prefixes'],D/(name+'.pack'));projection['pack']['path']=name+'.pack';(D/(name+'-projection.json')).write_text(json.dumps(projection,indent=2)+'\n','utf8')
 receiver=T/('physical-snapshot-r3-'+name+'-offline-receiver-20261202');assert not receiver.exists();receipts.append(restore_repository(receiver,projection,D))
q['syntax_units']=['Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativePhysicalModelData.cpp','Libraries/Nmsdk-PulseLib/Core/NNeuronTimeLearner.cpp','Libraries/Nmsdk-PulseLib/Core/NNeuronTimeLearnerBranch.cpp','App/NeuroModelerConsole/TimeLearnerTrainingJob.cpp','Tests/Integration/Libraries/Test_PulseLib_PhysicalModelData.cpp']
p=D/'worker.py';text=p.read_text('utf8');text=text.replace('import os,sys,json,subprocess,threading,time,traceback,shutil,hashlib,importlib.util,signal','import os,sys,json,subprocess,threading,time,traceback,shutil,hashlib,importlib.util,signal,shlex')
anchor="            command(out,'compile',[q['cmake'],'--build',build,'--target','NeuroModelerConsole','Test_PulseLib_StorageComponents','--parallel','2'],21600,sdk)";assert text.count(anchor)==1
preflight='''            compile_rows=load(build/'compile_commands.json');syntax_results=[]
            for index,name in enumerate(q['syntax_units']):
                matches=[row for row in compile_rows if Path(row['file']).resolve()==sdk/name]
                require(bool(matches),'physical_snapshot_compile_unit_missing:'+name)
                for number,row in enumerate(matches):
                    original=row.get('arguments')or shlex.split(row['command']);args=[];skip=False
                    for argument in original:
                        if skip:skip=False;continue
                        if argument in ('-o','-MF','-MT','-MQ'):skip=True;continue
                        if argument in ('-c','-MD','-MMD','-MP'):continue
                        args.append(argument)
                    require(not skip and '-c'in original and str(sdk/name)in args,'physical_snapshot_compile_command_scope')
                    command(out,'syntax-'+str(index)+'-'+str(number),[*args,'-fsyntax-only'],1200,Path(row['directory']))
                    syntax_results.append(dict(source=name,variant=number,returncode=0))
            write(out/'syntax-readback.json',dict(translation_units=q['syntax_units'],checks=syntax_results,full_build_or_native_tests_confirmed=False))
'''
text=text.replace(anchor,preflight+anchor);ast.parse(text,feature_version=(3,10));p.write_text(text,'utf8')
plan=json.loads((D/'source-plan.json').read_bytes());plan.update(job_id=job,root_commit=root,pulse_commit=pulse,offline_restore=receipts,prior_source_review_cancel=json.loads((T/'tl-physical-snapshot-r2-source-review-cancel-20261202.json').read_bytes()));(D/'source-plan.json').write_text(json.dumps(plan,indent=2)+'\n','utf8')
q['assets']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.is_file()and p.name not in ('worker.py','request.json')};q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('12',q['base'],job,D,memory=q['controller_memory_bytes'],wall=210000,transport_timeout=160,cpu_quota_percent=200);value=dict(request=q,launch=launch);(T/'tl-physical-snapshot-native10-dispatch-20261202-r3.json').write_text(json.dumps(value,indent=2)+'\n','utf8');print(json.dumps(dict(job_id=job,root=root,pulse=pulse,launch=launch,early_native_syntax_units=5,offline_restores=len(receipts))))

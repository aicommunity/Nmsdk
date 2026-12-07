from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,time,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');head='4ce92169a0eaeaa529d4b6978de4f6725fd6df22';source=b/'source-count-training-a2';c=b/'controls/windows-branch-count-m4-a3';output=b/'jobs'/c.name
 assert not source.exists() and not c.exists() and not output.exists();c.mkdir()
 env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',PYTHONDONTWRITEBYTECODE='1');start=time.monotonic()
 def git(*args,input=None,cwd=b):
  return subprocess.run(['git','-c','maintenance.auto=false','-c','gc.auto=0',*args],cwd=cwd,env=env,input=input,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=120,check=True).stdout
 git('clone','--filter=blob:none','--no-checkout','--depth','1','--single-branch','--branch','codex/timelearner-diagnostic-source-memory','--no-tags','--no-recurse-submodules','https://github.com/aicommunity/Nmsdk.git',str(source))
 assert git('-C',str(source),'rev-parse','HEAD').decode().strip()==head,'cloned_head_changed'
 git('-C',str(source),'config','core.autocrlf','false');git('-C',str(source),'config','core.longpaths','true');git('-C',str(source),'sparse-checkout','init','--no-cone')
 git('-C',str(source),'sparse-checkout','set','--no-cone','--stdin',input=b'/Scripts/StructTrain/TimeLearner/\n/Scripts/__init__.py\n/Scripts/StructTrain/__init__.py\n');git('-C',str(source),'checkout','--detach',head)
 assert not git('-C',str(source),'status','--porcelain','--ignore-submodules=all').strip()
 sys.path.insert(0,str(source));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.prepared_count_training import matched_count_job,factor_control_job
 from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job
 from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
 from Scripts.StructTrain.TimeLearner import windows_process
 old_controls=b/'controls/windows-offline-n4-branch-on-a2';prior=json.loads((old_controls/'specification.json').read_bytes());original_path=old_controls/'science-job.json';original=json.loads(original_path.read_bytes())
 assert original['sha256']==prior['science_job_sha256']=='b74a742e9c2b67edb298dd18d23ba9879f14f1c05b2e345b821fc16e599e1eb3'
 assert original['configuration']['model']['branch'] is True and len(original['configuration']['model']['initial_isi'])==4
 job=matched_count_job(original,'branch-count-normalization-M4/actual-windows-a3',maximum_synapses=128);factor=factor_control_job(job)
 validate_job('train',job);validate_job('preflight',factor)
 def write(p,v):
  with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
 write(c/'job.json',job);write(c/'factor-job.json',factor)
 sdk=Path(prior['source']);runtime=json.loads(Path(prior['runtime']).read_bytes());assert source_closure(sdk)==runtime['source_closure']
 runtime['windows_backend']=file_record(Path(windows_process.__file__));runtime['build_flags']['windows_backend_sha256']=runtime['windows_backend']['sha256'];runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(c/'runtime.json',runtime)
 spec=dict(kind='timelearner_matched_count_training',schema_version=1,python_source=str(source),python_root=head,sdk_source=str(sdk),original_job=file_record(original_path),job_file=file_record(c/'job.json'),factor_job_file=file_record(c/'factor-job.json'),run_id=job['configuration']['run_id'],maximum_synapses=128,output=str(output),worker_sha256=file_record(source/'Scripts/StructTrain/TimeLearner/prepared_count_training.py')['sha256'],native_memory_bytes=16*1024**3,native_wall_seconds=39600,preflight_wall_seconds=900,minimum_free_bytes=10*1024**3,maximum_output_bytes=8*1024**3)
 assert shutil.disk_usage(b).free>=spec['minimum_free_bytes']+spec['maximum_output_bytes'];write(c/'specification.json',spec)
 def quote(v):return "'"+str(v).replace("'","''")+"'"
 dispatcher="\n".join(["$ErrorActionPreference = 'Stop'","$env:PYTHONDONTWRITEBYTECODE = '1'",'Set-Location -LiteralPath '+quote(source),'& '+quote(sys.executable)+' -B -m Scripts.StructTrain.TimeLearner.prepared_count_training --controls '+quote(c)+' 1> '+quote(c/'controller.stdout.log')+' 2> '+quote(c/'controller.stderr.log'),'$result = $LASTEXITCODE','exit $result'])+'\n'
 (c/'dispatch.ps1').write_text(dispatcher,encoding='utf-8')
 git('init','--initial-branch=codex/matched-count-M4',cwd=c);git('config','user.name','TimeLearner worker',cwd=c);git('config','user.email','timelearner-worker@localhost',cwd=c);git('add','--','job.json','factor-job.json','runtime.json','specification.json','dispatch.ps1',cwd=c);git('commit','-m','Declare matched Branch M=4 count-normalization cold training and real factor preflight',cwd=c)
 task_name='TimeLearner-'+c.name
 ps="\n".join(["$ErrorActionPreference = 'Stop'","$service = New-Object -ComObject 'Schedule.Service'",'$service.Connect()','$folder = $service.GetFolder('+quote(chr(92))+')',"$running = @($folder.GetTasks(0) | Where-Object { $_.Name.StartsWith('TimeLearner-') -and $_.State -eq 4 })","if ($running.Count -gt 0) { throw 'A TimeLearner task is already running; no new task admitted' }",'$definition = $service.NewTask(0)',"$definition.RegistrationInfo.Description = 'Finite matched Branch M=4 cold count-normalization experiment; owned native Job and complete primary retained'",'$definition.Settings.Enabled = $true','$definition.Settings.Hidden = $true','$definition.Settings.StartWhenAvailable = $true',"$definition.Settings.ExecutionTimeLimit = 'PT12H'",'$definition.Settings.DisallowStartIfOnBatteries = $false','$definition.Settings.StopIfGoingOnBatteries = $false','$definition.Settings.MultipleInstances = 2','$definition.Principal.UserId = $env:USERNAME','$definition.Principal.LogonType = 2','$definition.Principal.RunLevel = 0','$action = $definition.Actions.Create(0)',"$action.Path = 'powershell.exe'",'$action.Arguments = '+quote('-NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -File "'+str(c/'dispatch.ps1')+'"'),'$action.WorkingDirectory = '+quote(source),'$task = $folder.RegisterTaskDefinition('+quote(task_name)+', $definition, 6, $env:USERNAME, $null, 2)','$instance = $task.Run($null)',"@{task=$task.Name; state=$task.State; instance_guid=$instance.InstanceGuid; engine_pid=$instance.EnginePID; last_result=$task.LastTaskResult} | ConvertTo-Json -Depth 4 -Compress"])
 r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30,check=True)
 task=json.loads(r.stdout.strip());write(c/'task-dispatch.json',task)
 print(json.dumps(dict(dispatched=True,controls=str(c),controls_commit=git('rev-parse','HEAD',cwd=c).decode().strip(),python_root=head,sdk_source_root=prior['source_root'],runtime_fingerprint=runtime['runtime_fingerprint'],job_sha256=job['sha256'],original_job_sha256=original['sha256'],factor_job_sha256=factor['sha256'],task=task,initial_synapses=[i['synapses'] for i in job['configuration']['model']['inputs']],normalization='N0',maximum_nonanchor_synapses=128,all_resistances_fixed=True,training_only_after_two_real_preflights=True,full_primary_audit_pending=True,seconds=time.monotonic()-start,scientific_verdict=None)))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None)))

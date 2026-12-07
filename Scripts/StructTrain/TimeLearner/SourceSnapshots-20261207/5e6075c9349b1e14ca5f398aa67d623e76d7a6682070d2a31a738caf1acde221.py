import json,traceback
try:
 from pathlib import Path,PurePosixPath
 import base64,hashlib,json,os,subprocess,sys
 sys.dont_write_bytecode=True
 base=Path('C:/Projects/TimeLearnerWorker')
 source=base/'source-delay-connected-fixture-native-win-ax3'
 controls=base/'controls/delay-connected-fixture-native-win-ax3'
 transfer=base/'git-transfers/delay-connected-fixture-native-win-ax3'
 rootsha='ada301b74b2b8cad1a43ca6add8c31d01a76ecfd';pulsesha='01eed43124e6dbb424c192d7a5b2045c1d4a22cf';rdksha='561986e9f336ee5914e2d119de90b005e06f3639'
 assert all(not p.exists() for p in (source,controls,transfer))
 prior=json.loads((base/'git-transfers/frozen-physical-model-evaluation-win-a2/git-delivery.json').read_bytes())
 assert prior['root']=='28f748a17c9ff870790c263d563ad268c77219f1'
 env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',GIT_OPTIONAL_LOCKS='0',PYTHONDONTWRITEBYTECODE='1')
 def git(repo,*args,data=None):
     return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-c','submodule.recurse=false','-C',str(repo),*args],input=data,stderr=subprocess.PIPE,timeout=120,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
 def digest(path):
     with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
 def raw(value):return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode('utf-8')
 roles=[r['role'] for r in prior['records'] if r['role']!='root'];records=[]
 transfer.mkdir(parents=True)
 
 policy_checks=[]
 def hydrate_policies(repo,role):
     mapping={'root':'Nmsdk','Rdk':'Rdk','Bin':'Nmsdk-Bin','Libraries/Nmsdk-PulseLib':'Nmsdk-PulseLib'}
     url='https://github.com/aicommunity/'+mapping.get(role,role.split('/')[-1])+'.git'
     git(repo,'config','remote.origin.url',url)
     policies=[]
     for item in git(repo,'ls-tree','-r','-z','HEAD').split(b'\0'):
         if not item:continue
         header,name=item.split(b'\t',1);mode,kind,oid=header.decode().split();name=name.decode()
         if kind=='blob' and PurePosixPath(name).name in ('.gitignore','.gitattributes','.gitmodules'):
             policies.append((name,oid))
     prior_env=dict(env,GIT_NO_LAZY_FETCH='1')
     before=subprocess.run(['git','-C',str(repo),'status','--porcelain','--untracked-files=all','--ignore-submodules=all'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
     for name,oid in policies:
         raw_policy=subprocess.check_output(['git','-C',str(repo),'cat-file','blob',oid],env=dict(env,GIT_NO_LAZY_FETCH='0'),stderr=subprocess.PIPE,timeout=90,creationflags=subprocess.CREATE_NO_WINDOW)
         assert len(raw_policy)<=1024**2
     after=git(repo,'status','--porcelain','--untracked-files=all','--ignore-submodules=all')
     assert not after.strip()
     policy_checks.append(dict(role=role,policy_objects=len(policies),before_returncode=before.returncode,before_stderr=before.stderr.decode('utf-8',errors='replace')[-1500:],after_clean=True))
 
 for old in prior['records']:
     role=old['role'];repo=source if role=='root' else source/role
     changed=role in ('root','Libraries/Nmsdk-PulseLib','Rdk','Bin')
     if changed:
         sha={'root':rootsha,'Rdk':rdksha,'Libraries/Nmsdk-PulseLib':pulsesha,'Bin':'2c285cb472134fc92394153c089603a830a03f70'}[role]
         url='https://github.com/aicommunity/'+{'root':'Nmsdk','Rdk':'Rdk','Libraries/Nmsdk-PulseLib':'Nmsdk-PulseLib','Bin':'Nmsdk-Bin'}[role]+'.git'
         assert not repo.exists() or (repo.is_dir() and not list(repo.iterdir()))
         repo.mkdir(parents=True,exist_ok=True);git(repo,'init','-q','--initial-branch=codex/pinned-source-snapshot');git(repo,'remote','add','origin',url)
         git(repo,'fetch','--depth','1','--filter=blob:none','origin',sha)
         assert git(repo,'rev-parse','FETCH_HEAD').decode().strip()==sha
         names=[]
         for entry in git(repo,'ls-tree','-r','-z',sha).split(b'\0'):
             if not entry:continue
             header,name=entry.split(b'\t',1);mode,kind,oid=header.decode().split();name=name.decode()
             if kind!='blob':continue
             wanted=(name in {p[len(role)+1:] for p in prior['namespace'] if p.startswith(role+'/')}) if role in ('Rdk','Bin') else role!='root' or name.split('/')[0] not in ('Docs','Reports')
             if wanted or PurePosixPath(name).name in ('.gitattributes','.gitignore','.gitmodules'):
                 assert mode in ('100644','100755');names.append(name)
         record=dict(role=role,commit=sha,transport='direct Git shallow filtered clone',file_count=len(names))
     else:
         sha=old['commit'];assert git(source,'rev-parse',rootsha+':'+role).decode().strip()==sha
         assert not repo.exists() or (repo.is_dir() and not list(repo.iterdir()))
         repo.mkdir(parents=True,exist_ok=True);git(repo,'init','-q')
         binary=base64.b64decode(old['git_pack_base64'],validate=True)
         assert len(binary)==old['bytes'] and hashlib.sha256(binary).hexdigest()==old['sha256']
         pack=transfer/old['filename'];pack.write_bytes(binary)
         with pack.open('rb') as stream:
             subprocess.run(['git','-C',str(repo),'index-pack','--stdin','--promisor'],stdin=stream,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,timeout=120,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
         del binary
         (repo/'.git/shallow').write_text(sha+'\n',encoding='utf-8',newline='\n')
         for key,value in [('core.repositoryformatversion','1'),('extensions.partialClone','origin'),('remote.origin.promisor','true')]:git(repo,'config',key,value)
         names=[name[len(role)+1:] for name in prior['namespace'] if name.startswith(role+'/')]
         assert len(names)==old['file_count']
         record={key:old[key] for key in ('role','commit','filename','bytes','sha256','file_count')}
         record['transport']='previous verified Git projection pack'
     for key,value in [('core.autocrlf','false'),('core.eol','lf'),('core.filemode','false'),('core.longpaths','true'),('gc.auto','0'),('maintenance.auto','false')]:git(repo,'config',key,value)
     patterns=['/'+''.join(('\\'+c) if c in '\\*?[]!' else c for c in name) for name in names]
     git(repo,'sparse-checkout','init','--no-cone')
     git(repo,'sparse-checkout','set','--no-cone','--stdin',data=('\n'.join(patterns)+'\n').encode())
     git(repo,'checkout','--detach',sha)
     hydrate_policies(repo,role)
     assert not git(repo,'status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip()
     records.append(record)
 env['GIT_NO_LAZY_FETCH']='1';os.environ.update(env)
 namespace={}
 for record in records:
     role=record['role'];repo=source if role=='root' else source/role
     entries={}
     for item in git(repo,'ls-tree','-r','-z',record['commit']).split(b'\0'):
         if item:
             header,name=item.split(b'\t',1);mode,kind,oid=header.decode().split()
             if kind=='blob':entries[name.decode()]=(mode,oid)
     for folder,children,files in os.walk(repo,followlinks=False):
         children[:]=[n for n in children if n!='.git' and not (role=='root' and (Path(folder)/n).relative_to(source).as_posix() in roles)]
         for name in [*children,*files]:assert not (Path(folder)/name).is_symlink() and not (Path(folder)/name).is_junction()
         for name in files:
             if name=='.git':continue
             path=Path(folder)/name;local=path.relative_to(repo).as_posix();mode,oid=entries[local]
             data=path.read_bytes();assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==oid
             namespace[path.relative_to(source).as_posix()]=dict(git_mode=mode,git_blob=oid,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
 assert len(namespace)==sum(r['file_count'] for r in records),len(namespace)
 sys.path.insert(0,str(source))
 from Scripts.StructTrain.TimeLearner.runtime import source_closure
 from Scripts.StructTrain.TimeLearner.collector_provenance import _literal_cases
 closure=source_closure(source);assert closure['root']['head']==rootsha and closure['Libraries/Nmsdk-PulseLib']['head']==pulsesha and closure['Rdk']['head']==rdksha
 selections=[('Test_PulseLib_ClassImages.cpp',['RdkIntegralXml','RdkXmlStorage']),('Test_PulseLib_BoundedTraining.cpp',['BoundedTrainingMeasuredBoundary','BoundedTrainingN1TimingNeighbourhood','BoundedTrainingBudgetBoundary']),('Test_PulseLib_PhysicalModelData.cpp',['NativePhysicalModelData']),('Test_PulseLib_NativeModelEditor.cpp',['NativeMeasuredBoundary','NativeTerminalSelection','NativeTerminalPlainPackage','NativeJointCapacitance','NativePostTuneBoundaryGuards']),('Test_PulseLib_CompositeTraining.cpp',['NativeTerminalCompositePackage','NativeActualCompositeTerminalRestore','NativeTerminalConfiguration','NativeTerminalConfiguredEntry','NativeTerminalRecoveryExport','NativeRecoveryPackage7'])]
 ids=[]
 for name,suites in selections:
     found,_=_literal_cases((source/'Tests/Integration/Libraries'/name).read_bytes(),suites);ids.extend(case for case in found if case.split('/')[0] in suites)
 assert len(ids)==len(set(ids))==108
 previous_ids=json.loads((base/'controls/terminal-physical-data8-win-a5/cohort.json').read_bytes())['expected_test_ids'];assert set(ids)==set(previous_ids)
 found,_=_literal_cases((source/'Tests/Integration/Libraries/Test_PulseLib_CompositeTraining.cpp').read_bytes(),['NativeMeasuredCount','NativeCompositeTraining'])
 extra=[case for case in found if case.startswith('NativeMeasuredCount/') or case in {'NativeCompositeTraining/ClassicN0FreshRepeatCaptureSearchFinal2000','NativeCompositeTraining/BranchN0FreshRepeatCaptureSearchFinal2000'}]
 assert len(extra)==6 and len(set(extra))==6;ids.extend(extra);assert len(ids)==len(set(ids))==114
 assert sum(x.startswith('RdkXmlStorage/') for x in ids)==4 and sum(x.startswith('RdkIntegralXml/') for x in ids)==4
 delay,_=_literal_cases((source/'Tests/Integration/Libraries/Test_PulseLib_DelayOwnership.cpp').read_bytes(),['TimeLearnerDelayOwnership']);assert len(delay)==18;ids.extend(delay);assert len(ids)==len(set(ids))==132
 profile=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
 namespace_raw=raw(namespace);namespace_blob=git(source,'hash-object','-w','--stdin',data=namespace_raw).decode().strip()
 spec=json.loads((base/'controls/frozen-physical-model-evaluation-win-a2/build-specification.json').read_bytes())
 spec.update(source_root=str(source),source_commit=rootsha,namespace_git_blob=namespace_blob,expected_source_files=len(namespace),build_root=str(base/'build-delay-connected-fixture-native-win-ax3'),runtime_root=str(base/'runtime-delay-connected-fixture-native-win-ax3'),output_root=str(base/'jobs/windows-delay-connected-fixture-native-sdk-build-ax3'),worker_sha256=digest(profile/'sdk-build.py'),profile_sha256={n:digest(profile/n) for n in ('vcpkg.json','triplets/x64-windows-tl.cmake')})
 assert digest(Path(spec['installed_dependencies'])/'vcpkg/status')==spec['installed_status_sha256']
 assert all(not Path(spec[k]).exists() for k in ('build_root','runtime_root','output_root'))
 spec_raw=raw(spec);spec_blob=git(source,'hash-object','-w','--stdin',data=spec_raw).decode().strip()
 controls.mkdir(parents=True);git(controls,'init','-q')
 for key,value in [('user.name','TimeLearner Agent'),('user.email','timelearner@local'),('core.autocrlf','false')]:git(controls,'config',key,value)
 (controls/'.gitattributes').write_text('* -text\n',encoding='utf-8',newline='\n')
 for name,value in [('namespace.json',namespace),('build-specification.json',spec),('cohort.json',dict(expected_test_ids=ids,count=132,Delay_ownership_cases=18,native_114_preserved=True,platform_exclusions=[],original108_preserved=True,new_native_measured_count=4,existing_native_N0_capture_final=2,original_cases_preserved=78,integral_xml_regressions=4,xml_cursor_cache_regressions=4,previous_81_preserved=True,previous_86_preserved=True,terminal_recovery_export_regressions=8,existing_recovery_package_regressions=14,extended_terminal_data_cases=16)),('git-delivery.json',dict(root=rootsha,pulse=pulsesha,rdk=rdksha,records=records)),('source-closure.json',closure)]:
     (controls/name).write_bytes(raw(value))
 (controls/'prepare.py').write_bytes(Path(__file__).read_bytes())
 (controls/'git-policy-hydration.json').write_bytes(raw(policy_checks))
 (controls/'PLAN.ru.md').write_text('Isolated full SDK for Delay candidate: root ada301b7/Pulse01eed431/Rdk561986e9/Bin2c285cb4. Source/runtime of original science unchanged. Original114 declared native cases retained plus18 real Delay contracts. Build alone does not execute/admit science or accept a fix. VS2026 Release one compiler,4GiB7200s. Shared dependencies read-only. Heavy artifacts outside root Git.\n',encoding='utf-8')
 
 git(controls,'add','-f','.');git(controls,'commit','-qm','Prepare isolated Delay SDK with native114 and eighteen real component contracts')
 assert git(controls,'rev-parse','HEAD:namespace.json').decode().strip()==namespace_blob
 assert git(controls,'rev-parse','HEAD:build-specification.json').decode().strip()==spec_blob
 result=dict(prepared=True,started=False,source=str(source),root=rootsha,pulse=pulsesha,rdk=rdksha,namespace_files=len(namespace),namespace_blob=namespace_blob,specification_blob=spec_blob,controls=str(controls),controls_commit=git(controls,'rev-parse','HEAD').decode().strip(),launch_script=str(profile/'launch-sdk-build.ps1'),attempt='windows-delay-connected-fixture-native-sdk-build-ax3',expected_cpp_tests=132,Delay_ownership_cases=18,extended_cases=16,source_closure=closure,build_specification=spec,scientific_worker_admitted=False)
 (transfer/'preparation.json').write_bytes(raw(result));print(json.dumps(result))
except BaseException as e:
 failure=dict(prepared=False,reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None);p=base/'source-preparations/delay-connected-fixture-native-win-ax3/preparation-error.json';p.write_text(json.dumps(failure,indent=2)+'\n');print(json.dumps(failure))

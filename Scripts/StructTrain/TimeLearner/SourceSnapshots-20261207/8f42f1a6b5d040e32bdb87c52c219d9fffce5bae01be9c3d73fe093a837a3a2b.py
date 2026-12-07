import json,traceback
try:
 from pathlib import Path,PurePosixPath
 import base64,hashlib,json,os,subprocess,sys
 sys.dont_write_bytecode=True
 base=Path('C:/Projects/TimeLearnerWorker')
 source=base/'source-physical-threshold-DATA3-sdk43-win-dg21'
 controls=base/'controls/physical-threshold-DATA3-sdk43-win-dg21'
 transfer=base/'git-transfers/physical-threshold-DATA3-sdk43-win-dg21'
 rootsha='891a75b39b2b020025aedc7e6158f89fd2f25ed2';pulsesha='f2ea795b5a9c4166b1c6b5329bf61b0fff298b3f';rdksha='561986e9f336ee5914e2d119de90b005e06f3639'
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
 selections=[('Test_PulseLib_PhysicalModelData.cpp',['NativePhysicalModelData','NativePhysicalDataConversion','NativePhysicalThresholdCandidate','NativePhysicalDynamicsContinuity']),('Test_PulseLib_NativeModelEditor.cpp',['NativeThresholdContract','NativeThresholdCandidate','NativeCalibrationPrecondition','NativeDiagnosticThreshold'])]
 ids=[]
 for name,suites in selections:
     found,_=_literal_cases((source/'Tests/Integration/Libraries'/name).read_bytes(),suites);ids.extend(case for case in found if case.split('/')[0] in suites)
 assert len(ids)==len(set(ids))==43,ids
 assert set(ids)==set(['NativePhysicalModelData/ClassicCompleteGraphAndAsymmetricInputsRoundtripWithoutProofAuthority', 'NativePhysicalModelData/BranchCompleteGraphAndAsymmetricInputsRoundtripWithoutProofAuthority', 'NativePhysicalModelData/ResignedParameterOrClassContradictionsCannotReplaceTheNativeGraph', 'NativePhysicalModelData/DataCannotAcquireCertificateCheckpointOrDifferentTrainingTargetByResigning', 'NativePhysicalModelData/ClassicFrozenDataMatchesFullSourceTargetAndFoilWithoutProofAuthority', 'NativePhysicalModelData/BranchFrozenDataMatchesFullSourceTargetAndFoilWithoutProofAuthority', 'NativePhysicalDataConversion/ClassicPostTuneAllModesMatchFullNativeConversionWithoutHistoryOrAuthority', 'NativePhysicalDataConversion/BranchPostTuneAllModesMatchFullNativeConversionWithoutHistoryOrAuthority', 'NativePhysicalDataConversion/ClassicTargetAndFoilMatchFullNativeConversion', 'NativePhysicalDataConversion/BranchTargetAndFoilMatchFullNativeConversion', 'NativePhysicalDataConversion/ResignedTransitionCannotChangeGraphSourceOrAcquireAuthority', 'NativePhysicalDataConversion/BranchN1UsesDeclaredReferenceDataAndNativeBounds', 'NativePhysicalThresholdCandidate/NativeData1AndData2MatchFullCandidateGraphAndKeepOriginalBoundary', 'NativePhysicalThresholdCandidate/RejectsSoloChainingNonfiniteAndResignedExtraEdits', 'NativePhysicalThresholdCandidate/ClassicTargetAndFoilMatchFullCandidateWithActualSpikes', 'NativePhysicalThresholdCandidate/BranchTargetAndFoilMatchFullCandidateWithActualSpikes', 'NativePhysicalDynamicsContinuity/Classic2000', 'NativePhysicalDynamicsContinuity/Branch2000', 'NativePhysicalDynamicsContinuity/Classic20000', 'NativePhysicalDynamicsContinuity/Branch20000', 'NativePhysicalModelData/FrozenDataRejectsSoloAndResignedThresholdMetadata', 'NativeThresholdContract/StorageAliasesUseActualImplementations', 'NativeThresholdContract/SignedIaFImageProducesMeasuredSpike', 'NativeThresholdCandidate/ClassicN0_2000', 'NativeCalibrationPrecondition/LegacyClassicN0_2000', 'NativeCalibrationPrecondition/LegacyBranchN0_2000', 'NativeCalibrationPrecondition/LegacyClassicN0_20000', 'NativeCalibrationPrecondition/LegacyBranchN0_20000', 'NativeCalibrationPrecondition/LegacyClassicN1_2000', 'NativeCalibrationPrecondition/LegacyBranchN1_2000', 'NativeCalibrationPrecondition/LegacyClassicN1_20000', 'NativeCalibrationPrecondition/LegacyBranchN1_20000', 'NativeCalibrationPrecondition/LegacyClassicModelSpec2N1_2000', 'NativeCalibrationPrecondition/LegacyBranchModelSpec2N1_2000', 'NativeThresholdCandidate/ClassicN1_2000', 'NativeThresholdCandidate/BranchN0_2000', 'NativeThresholdCandidate/BranchN1_2000', 'NativeThresholdCandidate/ClassicN0_20000', 'NativeThresholdCandidate/ClassicN1_20000', 'NativeThresholdCandidate/BranchN0_20000', 'NativeThresholdCandidate/BranchN1_20000', 'NativeDiagnosticThreshold/ClassicN1', 'NativeDiagnosticThreshold/BranchN1'])
 assert sum(x.split('/')[0] in {'NativePhysicalModelData','NativePhysicalDataConversion','NativePhysicalThresholdCandidate','NativePhysicalDynamicsContinuity'}for x in ids)==21
 assert sum(x.startswith('NativeCalibrationPrecondition/')for x in ids)==10
 profile=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
 namespace_raw=raw(namespace);namespace_blob=git(source,'hash-object','-w','--stdin',data=namespace_raw).decode().strip()
 spec=json.loads((base/'controls/frozen-physical-model-evaluation-win-a2/build-specification.json').read_bytes())
 spec.update(source_root=str(source),source_commit=rootsha,namespace_git_blob=namespace_blob,expected_source_files=len(namespace),build_root=str(base/'build-physical-threshold-DATA3-sdk43-win-dg21'),runtime_root=str(base/'runtime-physical-threshold-DATA3-sdk43-win-dg21'),output_root=str(base/'jobs/windows-physical-threshold-DATA3-sdk43-build-dg21'),worker_sha256=digest(profile/'sdk-build.py'),profile_sha256={n:digest(profile/n) for n in ('vcpkg.json','triplets/x64-windows-tl.cmake')})
 assert digest(Path(spec['installed_dependencies'])/'vcpkg/status')==spec['installed_status_sha256']
 assert all(not Path(spec[k]).exists() for k in ('build_root','runtime_root','output_root'))
 spec_raw=raw(spec);spec_blob=git(source,'hash-object','-w','--stdin',data=spec_raw).decode().strip()
 controls.mkdir(parents=True);git(controls,'init','-q')
 for key,value in [('user.name','TimeLearner Agent'),('user.email','timelearner@local'),('core.autocrlf','false')]:git(controls,'config',key,value)
 (controls/'.gitattributes').write_text('* -text\n',encoding='utf-8',newline='\n')
 for name,value in [('namespace.json',namespace),('build-specification.json',spec),('cohort.json',dict(expected_test_ids=ids,count=43,DATA_physics_cases=21,threshold_contract_cases=2,threshold_candidate_cases=8,legacy_calibration_preconditions=10,diagnostic_cases=2,platform_exclusions=[])),('git-delivery.json',dict(root=rootsha,pulse=pulsesha,rdk=rdksha,records=records)),('source-closure.json',closure)]:
     (controls/name).write_bytes(raw(value))
 (controls/'prepare.py').write_bytes(Path(__file__).read_bytes())
 (controls/'git-policy-hydration.json').write_bytes(raw(policy_checks))
 (controls/'PLAN.ru.md').write_text('Fresh isolated Windows SDK root891a75b3/Pulsef2ea795b/Rdk561986e9/Bin2c285cb4. DATA1/2/3 physical transport, threshold contracts and corrected N0 source43. Training objective/defaults unchanged. Source/runtime of original science remain immutable. Build alone neither admits models nor closes a full plan stage. Windows VS2026 Release one compiler,4GiB7200s; shared dependencies read-only. Heavy artifacts outside root Git.\n',encoding='utf-8')
 
 git(controls,'add','-f','.');git(controls,'commit','-qm','Prepare isolated DATA3 SDK with forty-three physical threshold and N0 source contracts')
 assert git(controls,'rev-parse','HEAD:namespace.json').decode().strip()==namespace_blob
 assert git(controls,'rev-parse','HEAD:build-specification.json').decode().strip()==spec_blob
 result=dict(prepared=True,started=False,source=str(source),root=rootsha,pulse=pulsesha,rdk=rdksha,namespace_files=len(namespace),namespace_blob=namespace_blob,specification_blob=spec_blob,controls=str(controls),controls_commit=git(controls,'rev-parse','HEAD').decode().strip(),launch_script=str(profile/'launch-sdk-build.ps1'),attempt='windows-physical-threshold-DATA3-sdk43-build-dg21',expected_cpp_tests=43,source_closure=closure,build_specification=spec,scientific_worker_admitted=False)
 (transfer/'preparation.json').write_bytes(raw(result));print(json.dumps(result))
except BaseException as e:
 failure=dict(prepared=False,reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None);p=base/'source-preparations/physical-threshold-DATA3-sdk43-win-dg21/preparation-error.json';p.write_text(json.dumps(failure,indent=2)+'\n');print(json.dumps(failure))

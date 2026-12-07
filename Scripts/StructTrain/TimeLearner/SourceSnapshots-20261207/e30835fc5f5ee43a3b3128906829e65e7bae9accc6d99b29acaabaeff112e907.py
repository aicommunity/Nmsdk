from pathlib import Path
import ast,json,os,sys,hashlib,shutil
T=Path(os.environ['TEMP']).resolve();oldD=T/'Worker4-physical-before-history-native10-20261202-controls';D=T/'Jump12-physical-before-history-native10-20261202-controls';assert not D.exists();shutil.copytree(oldD,D)
text=(T/'tl-C0-terminal-fixture-sdk-worker-20261202.py').read_text('utf8')
def replace(old,new):
 global text
 assert text.count(old)==1,old[:120];text=text.replace(old,new)
replace('timelearner_owned_C0_terminal_fixture_sdk','timelearner_owned_physical_snapshot_sdk')
start=text.index('        waiting=time.monotonic();prior=')
end=text.index('        require(shutil.disk_usage(B).free',start)
text=text[:start]+'''        waiting=time.monotonic();prior=Path(q['predecessor_output'])
        while True:
            require(not(C/'cancel.request').exists()and time.monotonic()-waiting<q['maximum_wait_seconds'],'physical_snapshot_wait_limit_or_cancel')
            require(shutil.disk_usage(B).free>=q['minimum_free_bytes'],'physical_snapshot_wait_disk_floor')
            mem=int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024
            require(mem>=pool.inspect()['capacity']['memory_bytes']+q['controller_memory_bytes']+3*1024**3,'physical_snapshot_waiter_host_headroom')
            if(prior/'terminal.json').is_file()or(prior/'failure.json').is_file():
                s=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show',q['predecessor_unit'],'-p','MainPID','-p','InvocationID'],text=True).splitlines())
                require(s['InvocationID']in('',q['predecessor_invocation_id']),'physical_snapshot_predecessor_unit_reused')
                if s['MainPID']=='0'and pool.inspect()['reserved']['slots']==0:break
            pending=O/'progress.pending.json';write(pending,dict(stage='waiting-for-closed-scientific-predecessor',new_Native_calls=0));os.replace(pending,O/'progress.json')
            time.sleep(10)
'''+text[end:]
replace("maximum_wall_seconds=1200,asan_options=''","maximum_wall_seconds=1800,asan_options=''")
start=text.index("            artifacts=out/'native-gate/native';proofs=[]")
end=text.index("            require(source_closure(sdk)==closure",start)
text=text[:start]+'''            artifacts=out/'native-gate/native';proofs=[]
            for topology in ('Classic','Branch'):
                for frequency in (2000,20000):
                    for normalization in ('N0','N1'):
                        stem='physical-snapshot-'+topology+'-'+str(frequency)+'-'+normalization
                        rows={role:record(artifacts/(stem+'-'+role+'.json'))for role in ('solo','recognition','candidate')}
                        solo=load(rows['solo']['path']);require(solo['schema_version']==4 and solo['certificate']is None and solo['capture_record']['training_outcome']=='external_stop','physical_snapshot_fixture_scope')
                        proofs.append(dict(profile=stem,files=rows))
            command(out,'python-reader',['/usr/bin/python3','-B',C/'reader.py',sdk,artifacts,out/'python-reader.json'],1800,sdk)
            reader=load(out/'python-reader.json');require(reader['testsRun']==4 and reader['errors']==reader['failures']==reader['skipped']==0,'physical_snapshot_python_reader_not_passed')
'''+text[end:]
replace('Both isolated build/test variants and all owned descendant groups closed; files retained.','Physical snapshot build, native tests and corpus reader closed; files retained.')
ast.parse(text,feature_version=(3,10));(D/'worker.py').write_text(text,'utf8')
reader='''from pathlib import Path
import json,os,sys,unittest
sys.dont_write_bytecode=True
source=Path(sys.argv[1]);artifacts=Path(sys.argv[2]);output=Path(sys.argv[3]);sys.path.insert(0,str(source));os.environ['TIMELEARNER_PHYSICAL_SNAPSHOT_DIR']=str(artifacts)
suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_physical_snapshot_native')
result=unittest.TextTestRunner(verbosity=2).run(suite)
value=dict(testsRun=result.testsRun,errors=len(result.errors),failures=len(result.failures),skipped=len(result.skipped),uses_real_native_corpus=True)
with output.open('x',encoding='utf8')as f:json.dump(value,f,indent=2);f.write('\\n')
sys.exit(0 if result.testsRun==4 and not(result.errors or result.failures or result.skipped)else 1)
'''
ast.parse(reader,feature_version=(3,10));(D/'reader.py').write_text(reader,'utf8')
old=json.loads((T/'tl-C0-terminal-fixture120-sdk-dispatch-20261202.json').read_bytes())['request'];plan=json.loads((D/'source-plan.json').read_bytes());job='Jump12-physical-before-history-native10-20261202'
q={k:v for k,v in old.items()if k in ('schema_version','base','actor','actor_commit','bound_inputs','old_packet_root','old_declaration','gtest_source','cmake','configure_options','make_wrapper_sha256','loader_environment','old_runtime_directory','minimum_free_bytes')}
q['configure_options']=dict(q['configure_options']);q.update(kind='timelearner_owned_physical_snapshot_sdk',job_id=job,unit='timelearner-'+job,predecessor_output='/home/user/Nmsdk-experiments/readbacks/classic-ns-geometry8-native-eval-jump12-20261202',predecessor_unit='timelearner-classic-ns-geometry8-native-eval-jump12-20261202.service',predecessor_invocation_id='1f85cb8236c84131a782406307ce64ef',controller_memory_bytes=8*1024**3,native_memory_bytes=6*1024**3,maximum_wait_seconds=180000,maximum_active_seconds=28800,maximum_output_bytes=20*1024**3,controller_CPU_quota_percent=200,new_Train=False)
q['variants']={'snapshot':dict(source='/home/user/Nmsdk-operators/physical-before-history-20261202',build='/home/user/Nmsdk-builds/'+job+'/snapshot/build',runtime='/home/user/Nmsdk-builds/'+job+'/snapshot/runtime',root_commit=plan['root_commit'],pulse_commit=plan['pulse_commit'],root_projection='root-projection.json',pulse_projection='pulse-projection.json')}
q['assets']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.is_file()and p.name not in ('worker.py','request.json')}
q['expected_test_ids']=['NativePhysicalSnapshot.'+name for name in ['ClassicNativeBurstRoundtripWithoutHistoryExport','BranchNativeBurstRoundtripWithoutHistoryExport','ClassicN0At2000','ClassicN1At2000','BranchN0At2000','BranchN1At2000','ClassicN0At20000','ClassicN1At20000','BranchN0At20000','BranchN1At20000']]
q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,files=len(list(D.iterdir())),new_assets_bytes=sum(p.stat().st_size for p in D.iterdir()if p.is_file()),root=q['variants']['snapshot']['root_commit'],pulse=q['variants']['snapshot']['pulse_commit'],whole_memory_GiB=14,maximum_output_GiB=20,source_projected_offline=True)))

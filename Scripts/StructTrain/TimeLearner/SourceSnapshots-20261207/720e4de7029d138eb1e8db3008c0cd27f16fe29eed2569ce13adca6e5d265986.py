from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import subprocess,json,sys,datetime
sys.dont_write_bytecode=True
B=Path('/home/user/Nmsdk-experiments');j='Jump12-BranchRs-candidate24-actual-model-recognition-20261201';C=B/'requests'/j;O=B/'readbacks'/j;unit='timelearner-'+j+'.service'
v=dict(x.split('=',1)for x in subprocess.check_output(['systemctl','--user','show',unit,'-p','MainPID','-p','InvocationID','-p','ControlGroup'],text=True).splitlines())
assert v['MainPID']=='3299320'and v['InvocationID']=='59d0b83a98844022aebe3d27facf1c1f'
assert subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip()=='37ff22e526ab4ca4f523afcd27045a4f71451bb2'
assert not O.exists()and not(B/'readbacks'/(j+'-prepare')).exists()
failed='timelearner-Jump12-BranchRs-candidate24-full-primary-audit-20261201.service';dep=dict(x.split('=',1)for x in subprocess.check_output(['systemctl','--user','show',failed,'-p','MainPID','-p','ActiveState','-p','ExecMainStatus'],text=True).splitlines());assert dep['MainPID']=='0'and not(B/'readbacks/Jump12-BranchRs-candidate24-full-primary-audit-20261201/terminal.json').exists()
new='timelearner-Jump12-BranchRs-candidate24-actual-stopped-DATA-recognition-20261201.service';live=subprocess.check_output(['systemctl','--user','show',new,'-p','MainPID','-p','InvocationID'],text=True);assert 'MainPID=770129\n'in live and'InvocationID=4629f0b5fc8642dea18f3ff08365780a\n'in live
subprocess.run(['systemctl','--user','stop',unit],check=True,capture_output=True)
after=subprocess.check_output(['systemctl','--user','show',unit,'-p','MainPID','-p','ActiveState','-p','ControlGroup'],text=True);assert 'MainPID=0\n'in after and not Path('/proc/3299320').exists()and not O.exists()
assert subprocess.check_output(['systemctl','--user','show',new,'-p','MainPID','-p','InvocationID'],text=True)==live
sys.path.insert(0,str(B/'operators/generated-json-197819aee79e-20261201'))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
P=B/'readbacks'/(j+'-superseded-controller-closure');assert not P.exists();P.mkdir()
proof=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),action='stop only superseded unstarted metadata wait',before=v,after=after,failed_dependency=dep,control_commit='37ff22e526ab4ca4f523afcd27045a4f71451bb2',source_output_and_preparation_absent=True,no_Native_calculation_started_by_stopped_controller=True,new_actual_DATA_study_not_changed=live,automatic_lease_recovery_tested=False)
rec=write_json_record(P/'closure.json',proof,output_root=P)
print(json.dumps(dict(proof=proof,record=rec['file'])))
'''
print(json.dumps(remote('Jump12-superseded-unstarted-wait-closure-cycle4-20261201','12',s)))

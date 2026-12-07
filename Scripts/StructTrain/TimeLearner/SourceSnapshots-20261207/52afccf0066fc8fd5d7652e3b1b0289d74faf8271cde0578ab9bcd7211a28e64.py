from pathlib import Path
import base64,hashlib,json,subprocess,os,sys
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-two-sweep-primary-audit-ad4'
def git(*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(c),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30).decode().strip()
assert git('rev-parse','HEAD')=='30bb0e3719a083aa55469a3992d48a35d0871973'
bundle=c/'controls-transfer-ad6.bundle';assert not bundle.exists();git('bundle','create',str(bundle),'--all');raw=bundle.read_bytes();assert 0<len(raw)<128*1024
r=dict(kind='timelearner_control_Git_bundle_transfer',schema_version=1,controls_commit=git('rev-parse','HEAD'),controls_tree=git('rev-parse','HEAD^{tree}'),bundle_bytes=len(raw),bundle_sha256=hashlib.sha256(raw).hexdigest(),bundle_base64=base64.b64encode(raw).decode(),source_root='3d23acecf1308207c9f715be561a13bc2678a619',specification=json.loads((c/'specification.json').read_bytes()),new_neural_data_transferred=False,current_Train_or_audit_queue_restarted=False)
print(json.dumps(r,allow_nan=False))

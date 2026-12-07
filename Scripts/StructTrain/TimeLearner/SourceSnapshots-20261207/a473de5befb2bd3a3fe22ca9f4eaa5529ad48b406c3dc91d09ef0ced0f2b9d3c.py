from pathlib import Path
import base64,hashlib,io,json,subprocess,zipfile
b=Path('C:/Projects/TimeLearnerWorker');out=b/'jobs/windows-predecessor-and-two-sweep-prepared-Git-backup-h1';assert not out.exists();out.mkdir();files={};records=[]
for name in('windows-measured-count-predecessor-matrix-e1','windows-branch-count-two-sweeps-g2'):
 c=b/'controls'/name
 def git(*a):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*a],cwd=c,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 head=git('rev-parse','HEAD');tree=git('rev-parse','HEAD^{tree}');bundle=out/(name+'.bundle');git('bundle','create',str(bundle),'HEAD');git('bundle','verify',str(bundle));raw=bundle.read_bytes();assert len(raw)<4*1024**2;files[bundle.name]=raw;records.append(dict(job=name,commit=head,tree=tree,bundle_name=bundle.name,bundle_bytes=len(raw),bundle_sha256=hashlib.sha256(raw).hexdigest(),committed_files_only=True,dynamic_state_excluded=True,source_working_tree_not_changed=True))
metadata=dict(kind='timelearner_immutable_prepared_control_Git_backup',schema_version=1,controls=records,includes_exact_control_commits_and_configurations=True,original_running_workers_not_changed=True,no_native_run=True,scientific_verdict=None);files['prepared-controls.json']=(json.dumps(metadata,indent=2)+chr(10)).encode();buffer=io.BytesIO()
with zipfile.ZipFile(buffer,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
 for n,raw in files.items():z.writestr(n,raw)
payload=buffer.getvalue();(out/'prepared-controls.zip').write_bytes(payload);print(json.dumps(dict(archive_bytes=len(payload),archive_sha256=hashlib.sha256(payload).hexdigest(),archive_base64=base64.b64encode(payload).decode(),members={n:dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())for n,raw in files.items()},metadata=metadata)))

from tl_remote_api_20261130 import *
old=T/'Elder-quota-six-receipt-and-actual-DATA-recovery-20261130-controls';j='Elder-quota-six-receipt-and-actual-DATA-recovery-20261130-r2';D=T/(j+'-controls');D.mkdir();w=(old/'worker.py').read_text('utf8');a="a['native_execution_verified']is True and row['full_primary_data_audit_passed']is True";b="a['native_execution_verified']is False and a['training_audit']['package_digest_verified']is True and a['training_audit']['model_revision']==row['model_revision'] and row['full_primary_data_audit_passed']is True";assert w.count(a)==1;w=w.replace(a,b)
a="raw=file_record(O/'receipt.json');write(M/'terminal.json'";b="""previous=None;raw=None
 for attempt in range(6):
  try:
   current=file_record(O/'receipt.json')
   if current==previous:raw=current;break
   previous=current
  except RuntimeError:previous=None
  time.sleep(2)
 assert raw is not None,'owned_derived_receipt_not_settled'
 write(M/'terminal.json'""";assert w.count(a)==1;w=w.replace(a,b);ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=json.loads((old/'request.json').read_bytes());q.update(job_id=j,unit='timelearner-'+j,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(control_dispatch('11','/home/user/timelearner-refactor',j,D,memory=10*1024**3,wall=11000))

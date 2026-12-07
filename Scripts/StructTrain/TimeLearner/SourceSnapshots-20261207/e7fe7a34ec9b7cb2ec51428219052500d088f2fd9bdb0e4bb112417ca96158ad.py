from tl_data4_ops_20261206 import *
c='''from pathlib import Path
import json,sys,subprocess
B=Path('/home/user/timelearner-refactor');O=B/'maintenance/Data4Consolidation-20261207-a1/remaining-support-files-a1';r={}
for n in('result.json','failure.json'):
 if(O/n).is_file():r[n]=json.loads((O/n).read_bytes())
p=O/'bundle/bundle.json'
if p.is_file():
 x=json.loads(p.read_bytes());r['bundle']={k:x[k]for k in('archive_bytes','expanded_bytes','unique_content_bytes')};r['member_count']=len(x['members'])
x=json.loads((O/'original-paths.json').read_bytes());r['selected_count']=len(x['selected']);r['links']=x['filesystem_links'];r['process']=subprocess.run(['ps','-p','3442203','-o','pid,etime,pcpu,rss,stat,wchan:25,args'],capture_output=True,text=True).stdout
print(json.dumps(r))
'''
x=remote(11,c);save('tl-data4-Elder-support-progress-20261207.json',x);print(json.dumps(x,ensure_ascii=False)[:5000])

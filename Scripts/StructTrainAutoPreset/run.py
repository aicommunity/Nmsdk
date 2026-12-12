"""Run from repository root with Python 3.10+. No changes to the learner."""
import json,re,hashlib,time,subprocess,shutil,sys,statistics
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
cfg=Path('Bin/Configs/StructTrainAutoPreset')
prepared=cfg.parent/'StructTrainClassic/Prepared'
work=Path('Reports/StructTrainAutoPreset/_work')
exe=Path('Bin/Platform/Win/NeuroModelerConsole.exe').resolve()
m=json.loads((prepared/'manifest.json').read_text(encoding='utf-8-sig'))
ref=json.loads((cfg/'reference.json').read_text(encoding='utf8'))
patterns={str(d['id']):d['pattern'] for d in m['dataset']}
patterns['mean']=[(a+b)/2 for a,b in zip(patterns['51'],patterns['61'])]
ids=['51','61','mean',*map(str,m['selected_ids'])]
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def patch(p,props):
 s=p.read_text(encoding='utf-8-sig')
 for k,v in props.items():
  s,n=re.subn('(<'+k+' [^>]+>).*?(</'+k+'>)',lambda a:a[1]+str(v)+a[2],s,count=1,flags=re.S)
  if not n:raise ValueError(k)
 p.write_text(s,encoding='utf8')
def matrix(key):return '\n'.join(format(x,'.17g') for x in patterns[key])
def prepare():
 for key in ids:
  for kind in ['learner','trainer']:
   folder=cfg/(kind+'-'+key);folder.mkdir(parents=True,exist_ok=True)
   for f in (prepared/kind).glob('*.*'):
    if f.is_file():shutil.copyfile(f,folder/f.name)
   patch(folder/'Parameters_00.xml',{'InputPattern':matrix(key)})
 (cfg/'input_data.txt').write_text('\n'.join(matrix(str(i)).replace('\n',' ') for i in range(1,151)),encoding='ascii')
def get(s,k):
 x=re.search('<'+k+' [^>]*>(.*?)</'+k+'>',s,re.S)
 return x[1] if x else ''
def graph(p):
 s=(p/'Parameters_00.xml').read_text(encoding='utf8',errors='replace')
 xml=(p/'Model_00.xml').read_text(encoding='utf8',errors='replace')
 D=[];S=[]
 for i in range(1,6):
  seg=re.findall(fr'<Dendrite{i}_(\d+) Class=',xml)
  D.append(len(seg))
  if not seg:S.append(0);continue
  name=f'Dendrite{i}_{len(seg)}'
  body=xml.split('<'+name+' ',1)[-1].split('</'+name+'>')[0]
  S.append(len(re.findall(r'<ExcSynapse\d+ Class=',body)))
 ok=min(D+S)>0
 for k,v in [('DendriteLength',D),('NumSynapse',S)]:
  if get(s,k):ok &= list(map(int,get(s,k).split()))==v
 return dict(dendrites=D,synapses=S,consistent=ok,need=get(s,'IsNeedToTrain'),threshold=get(s,'LTZThreshold'),experiment=get(s,'ExperimentNum'))
def one(name,template,sec,props=None):
 p=(work/'runs'/name).resolve();result=p/'result.json'
 if result.exists():
  r=json.loads(result.read_text())
  if r['exe']==digest:return r
  raise RuntimeError('Separate evidence for a new build is required')
 p.mkdir(parents=True,exist_ok=True)
 for f in template.glob('*.*'):
  if f.name in ('Model_00.xml','Parameters_00.xml','Interface.xml','project.ini'):shutil.copyfile(f,p/f.name)
 if props:
  patch(p/'Parameters_00.xml',props)
  shutil.copyfile(cfg/'input_data.txt',p/'input_data.txt')
 cmd=[str(exe),'--config',str(p/'project.ini'),'--start-calc','--calc-time',str(sec),'--exit-after-calc','--save-project']
 r=dict(name=name,command=cmd,exe=digest,seconds=sec,files={f.name:sha(f) for f in p.glob('*.*')},state='failed')
 start=time.perf_counter()
 with (p/'console.log').open('wb') as log:
  try:
   z=subprocess.run(cmd,cwd=exe.parent,stdout=log,stderr=subprocess.STDOUT,timeout=max(600,sec*15))
   r.update(exit=z.returncode,wall=time.perf_counter()-start)
   if not z.returncode and (p/'History.xml').exists() and sha(p/'Model_00.xml')!=r['files']['Model_00.xml']:
    r.update(graph(p))
    r['state']='complete' if r['consistent'] and r['need']=='0' else 'intermediate'
   answers=[]
   for f in sorted(p.glob('output_data*.txt'),key=lambda f:int(re.search(r'\d+',f.name)[0])):
    lines=f.read_bytes().splitlines();vals=[int(x) for x in lines if x in (b'0',b'1')]
    fp=sum(v==1 and i//50!=1 for i,v in enumerate(vals))
    fn=sum(v==0 and i//50==1 for i,v in enumerate(vals))
    answers.append(dict(file=f.name,n=len(vals),fp=fp,fn=fn,errors=fp+fn if len(vals)==150 else None))
   r['answers']=answers
  except subprocess.TimeoutExpired:r.update(state='timeout',wall=time.perf_counter()-start)
 result.write_text(json.dumps(r,indent=2))
 print(name,r['state'],r.get('dendrites'),r.get('synapses'),round(r['wall'],2),flush=True)
 return r
def cold(key,rep,kind='learner'):
 case=kind+'-'+key
 prev=[x['iterations'] for x in ref['V1C'] if x['case']==case and x['iterations']]
 return one(case+'-r'+str(rep),cfg/case,round((max(prev)+1)/1.5,3) if prev else 38)
def transfer(key,target,rep):
 a=cold(key,rep)
 if a['state']!='complete':return
 t=work/'runs'/a['name']
 return one('warm-'+key+'-'+target+'-r'+str(rep),t,32,{'InputPattern':matrix(target),'IsNeedToTrain':1,'ExperimentMode':0,'ExperimentNum':0})
def sequence(rep):
 a=cold('51',rep)
 if a['state']!='complete':return
 t=work/'runs'/a['name']
 return one('51-61-r'+str(rep),t,1456,{'AdditionalInputPattern':matrix('61'),'InputPattern':matrix('61'),'IsNeedToTrain':1,'ExperimentMode':1,'ExperimentNum':2})
def recognize(key,rep):
 a=cold(key,rep)
 if a['state']=='complete':
  return one('iris-'+key+'-r'+str(rep),work/'runs'/a['name'],101,{'IsNeedToTrain':0,'ExperimentMode':1,'ExperimentNum':1})
if __name__=='__main__':
 mode=sys.argv[1]
 if mode=='prepare':prepare();sys.exit()
 digest=sha(exe)
 if mode=='pilot':cold('51',1);cold('22',1)
 if mode=='warm':
  with ThreadPoolExecutor(3) as pool:
   for j in [pool.submit(transfer,str(k),str(t),r) for r in range(1,4) for k in m['selected_ids'] for t in m['selected_ids'] if k!=t]:j.result()
 if mode=='full':
  with ThreadPoolExecutor(3) as pool:
   jobs=[]
   for rep in range(1,4):
    jobs.extend([pool.submit(sequence,rep),pool.submit(recognize,'mean',rep)])
    for key in ids:
     for kind in ['learner','trainer']:jobs.append(pool.submit(cold,key,rep,kind))
   for j in jobs:j.result()
  for i in range(6):cold('22','speed'+str(i))


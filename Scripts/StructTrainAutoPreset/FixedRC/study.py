from pathlib import Path
import sys,json,csv,shutil,statistics,zipfile,math
import xml.etree.ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'SynapseComparison'))
from matrix import *
from metrics import rows,physical
from configs import inputs
prior=out
report=out.parent/'FixedRC'
projects=base.parent/'FixedRC'
root=work/'Fixed'
def save(name,data):
 with (report/name).open('w',encoding='utf-8-sig',newline='') as h:
  w=csv.DictWriter(h,fieldnames=data[0]);w.writeheader();w.writerows(data)
def setup():
 report.mkdir(parents=True,exist_ok=True)
 for f in ('APValidation.exe','NeuroModelerConsole.exe'):
  assert sha(root/'runtime'/f)==json.loads((old/'version.json').read_text())['files'][f]
def cal(d):
 patch=dict(InputPattern='0.2 0.2 0.2 0.2 0.2',DendriteLength=' '.join([str(d)]*5),NumSynapse='1 2 3 4 5')
 run('Fixed',str(d),'B','cal',patch=patch,source=base/'Equal/22/B')
 p=root/f'{d}-B-cal'
 g=graphs(p)
 assert g[0]==g[2] and shape(g[0])==dict(D=[d]*5,S=[1,2,3,4,5])
 w=peaks(p)[1]
 return [dict(D=d,S=i+1,V=w['a'][i],ms=round(1000*(w['t'][i]-w['inputs'][i]),5)) for i in range(5)]
if __name__=='__main__' and sys.argv[1]=='cal':
 setup()
 with ThreadPoolExecutor(4) as pool:save('grid.csv',sum(pool.map(cal,range(1,24)),[]))

def table():
 import numpy as np
 def wave(d):return np.loadtxt(root/f'{d}-B-cal/wave.csv',delimiter=',')[:1333,5:10]
 a=wave(1)
 diag=[]
 lookup={}
 for d in range(1,24):
  b=wave(d)
  for n in range(1,6):
   y=a[:,n-1]
   lookup[d,n]=(max(y),.5*(int(y.argmax())-600))
   diag.append(dict(D=d,S=n,peak=max(y),delay_ms=lookup[d,n][1],max_error_V=float(abs(y-b[:,n-1]).max())))
  a=a.copy()
  for i in range(1,len(a)):a[i]=.95*a[i-1]+.05*a[i]
 save('kernel.csv',diag)
 assert max(x['max_error_V'] for x in diag)<1e-10
 return lookup
def model(n,d=23,h=.5):
 # Potentials in volts, time in ms. Two pulse samples at h=0.5.
 x=[0.]*(d+1)
 g=0.
 for k in range(round(366.5/h)):
  g=g+(1-g)*h if k*h<1 else g*(1-h/5)
  b=1+n*g*10/86
  x[0]+=h/10*b*(b-1-b*x[0])
  for i in range(1,d+1):x[i]+=h/10*(x[i-1]-x[i])
  yield x[1:]

def predict(h=.5):
 import numpy as np
 values={}
 for n in range(1,6):
  y=np.array(list(model(n,h=h)))
  for d in range(1,24):
   a=y[:,d-1]
   values[d,n]=(max(a),int(a.argmax())*h)
 return values

def diagnose():
 import numpy as np
 theory=predict()
 empirical=table()
 for k in keys:
  for m in '345':assert propose(theory,k,m)==propose(empirical,k,m)
 Y=np.array([list(model(n)) for n in range(1,6)])
 errors=[]
 for d in range(1,24):
  measured=np.loadtxt(root/f'{d}-B-cal/wave.csv',delimiter=',')[600:1333,5:10]
  for n in range(1,6):
   e=max(abs(measured[:,n-1]-Y[n-1,:,d-1]))
   assert e<1e-10
   errors.append(dict(D=d,S=n,abs_error=e))
 save('model-check.csv',errors)
 results=[]
 for h in [.5,.25,.1,.05,.01]:
  t=predict(h)
  for k in keys:
   d0,s0=parameters('Equal',k,'C')
   x=propose(t,k,'5')
   for i in range(4):
    gap=1000*(inputs[k][4]-inputs[k][i])
    d=d0[i]
    assert d==round(1-.1/math.log1p(-1/gap))
    n=min(range(1,6),key=lambda j:abs(t[d,j][0]-t[1,1][0]))
    results.append(dict(h=h,key=k,input=i+1,gap=gap,original=d,original_S=s0[i],fixed_S=n,
     predicted=x['D'][i],delta=x['D'][i]-d,delay_unit=t[d,1][1]-t[1,1][1],
     delay_fixed=t[d,n][1]-t[1,1][1],bias=t[d,n][1]-t[1,1][1]-gap))
 save('step.csv',results)


def propose(t,k,mode):
 d,s=parameters('Equal',k,'C')
 def count(j):return min(range(1,6),key=lambda n:abs(t[j,n][0]-t[1,1][0]))
 for i in range(4):
  if mode in '24':d[i]+=1
  if mode=='5':
   gap=1000*(inputs[k][4]-inputs[k][i])
   d[i]=min(range(1,24),key=lambda j:abs(t[j,count(j)][1]-t[1,1][1]-gap))
  if mode in '345':s[i]=count(d[i])
 return dict(D=d,S=s)
def generate(t):
 for k in keys:
  for m in '2345':
   x=propose(t,k,m)
   src=projects/k/m
   src.mkdir(exist_ok=True,parents=True)
   for f in (base/'Equal'/k/'C').iterdir():
    if f.suffix not in ['.xml','.ini']:continue
    shutil.copyfile(f,src/f.name)
    if f.name in ['Parameters_00.xml','Model_00.xml']:
     tree=ET.parse(f)
     for tag,field in [('DendriteLength','D'),('NumSynapse','S')]:
      tree.find('.//Subject/Parameters/'+tag).text=' '.join(map(str,x[field]))
     tree.write(src/f.name,encoding='utf-8')
def job(args):
 k,m,i=args
 src=projects/k/m
 info=run('Fixed',k,m,i,source=src)
 p=root/f'{k}-{m}-{i}'
 g=graphs(p)
 assert g[1]==g[2] and shape(g[0])==propose(T,k,m)
 assert info['events'][1].startswith('stop,')
 if i==1:
  native=run('Fixed',k,m,1,True,round(float(info['events'][1].split(',')[1])+.668,5),source=src)
  assert identical(native['graph'],g[1]) and native['need']=='0',(k,m)
if __name__=='__main__' and sys.argv[1]=='all':
 setup()
 T=predict()
 generate(T)
 with ThreadPoolExecutor(5) as pool:list(pool.map(job,[(k,m,i) for i in (1,2,3) for k in keys for m in '5432']))

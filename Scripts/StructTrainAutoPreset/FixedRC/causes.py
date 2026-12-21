from study import *
import numpy as np
def compare():
 records=[]
 for h in (.5,.25,.1,.05,.01):
  y=np.zeros(24)
  square=[]
  for t in range(round(330/h)):
   y[0]+=h/10*(float(t*h<1)-y[0])
   for i in range(1,len(y)):y[i]+=h/10*(y[i-1]-y[i])
   square.append(y.copy())
  rect=np.array(square).argmax(0)*h
  bio={n:np.array(list(model(n,h=h))).argmax(0)*h for n in range(1,10)}
  baseline=bio[1][0]
  for k in keys:
   ds,ss=parameters('Equal',k,'C')
   for i,(d,s) in enumerate(zip(ds[:4],ss)):
    gap=1000*(inputs[k][4]-inputs[k][i])
    # Delays relative to the single-segment calibration branch.
    records.append(dict(h=h,key=k,input=i+1,D=d,S=s,gap=gap,
     ideal=-1/math.expm1(-.1/(d-1))-1-gap,
     rectangular=rect[d-1]-rect[0]-gap,with_soma=rect[d]-rect[1]-gap,
     bio_one=bio[1][d-1]-baseline-gap,bio_original=bio[s][d-1]-baseline-gap))
 save('causes.csv',records)
if __name__=='__main__':compare()

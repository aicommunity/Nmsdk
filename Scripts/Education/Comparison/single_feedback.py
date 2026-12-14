from campaign import root,table,np
from math import expm1
folder='Results/GUI-Replay/Activation/Recharge'
def simulate(hz,method,delay,pulse,init):
    x,y,rho=-init,init,0.
    levels=[0]*delay
    values=[]
    for i,stim in enumerate(pulse):
        factor=-expm1(-.5/hz/(.001 if stim else .005))
        mid=rho+(stim-rho)*factor
        rho=mid+(stim-mid)*factor
        feedback=2*levels[-delay]
        def step(v,drive,s):
            k=s*s/(hz*.01)
            return v+((drive-feedback)/s-v)*(k if method=='Euler' else -expm1(-k))
        x=step(x,-1. if i else 0.,1+.5*mid)
        y=step(y,.93 if i else 0.,1.)
        v=x+y
        values.append(v)
        levels.append(int(v>(-.1 if levels[-1] else -.055)))
    return np.array(values),np.array(levels[delay:])

if __name__=='__main__':
    rows=[]
    for hz in (8000,16000,32000,64000):
        for method in ('Euler','exact'):
            for delay in (1,2):
                for init in (0,1):
                    stage=1 if method=='Euler' else 2
                    with np.load(root/folder/f'{hz}-S{stage}.npz') as raw:
                        signal=raw['PGenerator.Output'][:,0]
                        v,y=simulate(hz,method,delay,signal,init)
                        on=np.flatnonzero(np.diff(y,prepend=0)>0)
                        off=np.flatnonzero(np.diff(y,prepend=0)<0)
                        on=on[on>=hz//10];off=off[off>=hz//10]
                        assert len(on)==len(off)>0
                        check=(stage==1 and delay==2 and init==1) or (stage==2 and delay==1 and init==0)
                        error=None
                        if check:
                            error=max(abs(v-raw['NSingle.LTZone.OutputPotential'][:,0]))
                            assert error<1e-12,(hz,stage,error)
                            assert np.array_equal(y,raw['NSingle.LTZone.Output'][:,0])
                        end=on[1] if len(on)>1 else len(v)
                        rows.append([hz,method,delay,init,len(on),on[0],off[0],v[off[0]],v[off[0]+1],
                                     min(v[on[0]:end]),stage if check else None,error])
    table(folder+'/Feedback','Hz method lag_ticks initial_magnitude count first_on first_off at_off next minimum stage max_error_au',rows)
    for hz in (8000,16000,32000,64000):
        print(hz,[r[4] for r in rows if r[0]==hz],max(r[-1] or 0 for r in rows if r[0]==hz))

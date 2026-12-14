"""Reproduce the 2015 N05 pair with the 2015 mask coefficients and topology."""
from recurrent import prepare,traces,protocol,inertia,Path,root,sys,json
from copy import deepcopy

folder=root/'Results/Recurrent2015'
spec=root/'Experiments/Recurrent2015.json'

def design():
    current=json.loads(protocol.read_text())
    source=current['batches']
    batches=[]
    for p in (200,20,35):
        for k in (0,1):
            b=deepcopy(next(q for q in source if q['period_ms']==(p if p!=200 else 50) and q['return_ksi']==k))
            b.update(period_ms=p,group=f'OldT{p}K{k}',frequency=1000/p,motor_ksi=1.,hz=[8000,32000],
                     mode={200:'A',20:'B_50',35:'B_T35_tol'}[p])
            if p==200:b['origin']='saved 2015 generator P1=200 ms'
            for c in b['cases']:c['stimulus']['frequency']=1000/p
            batches.append(b)
    current.update(revision='857280b819dad25cea10af94accf8a49fbe2fa2c',batches=batches,
        derivation='2015 MN_Renshow_system. Both Size3 Cell masks override Synapse2.ksi to 1. Simple Cell has no return link. Simple Cell1 returns to Size3 Cell1 port 5, Synapse3.ksi=1. k=0 and k=1 represent the two pairs in one Simulink scheme.',
        method='PulseLib S4 with 5 ms relay integration, NArticleNeuron RK4. MATLAB original ode45 for 200 ms, original and tight tolerances for 20 ms, tight tolerance for 35 ms. The two open treatments also check the effect of setting the gain of the second loop to zero.')
    spec.write_text(json.dumps(current,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

if __name__=='__main__':
    if sys.argv[1]=='design':design()
    else:inertia.run(Path(sys.argv[1]).resolve(),spec,folder,prepare,traces)

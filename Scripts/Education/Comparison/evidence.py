"""Summarize measured deviations without changing gates or tuning model parameters."""
from postprocess import *
from collections import defaultdict
def scientific():
    a=rows('Results/Measurements.csv')
    b=rows('Results/Comparison.csv')
    first=rows('Results/First-Divergence.csv')
    lookup={(r['group'],r['case'],r['Hz']):r for r in first}
    ix={(r['group'],r['case'],r['hz'],r['implementation']):r for r in a if r['trial']=='1'}
    reasons=[]
    for r in b:
        tag,c,hz=r['group'],r['case'],r['hz']
        f=lookup[tag,c,hz]
        nv=ix[tag,c,hz,'PulseLib']
        ev=ix[tag,c,hz,'NArticleNeuron']
        gap=abs(float(f['initial_native_au'])-float(f['initial_ref_au']))
        if tag.startswith('Grid_Fig'):
            description='shared Euler grid' if float(r['max_abs_au'])<1e-11 else 'residual requires channel/relay review'
            first_link='roundoff or none' if float(r['max_abs_au'])<1.e-11 else 'unresolved'
        elif tag.startswith('Factory'):
            description='registered settings include pulse-event input; no alignment'
            first_link='input port and defaults'
        elif tag in ('Controls','Bio2'):
            first_link='preset and initial state'
            description='profile experiment; compare actual parameters before causation'
        elif tag.startswith(('N0','Size')) or tag=='Table' and c!='Ksi':
            first_link='generator versus soma observation'
            description='native OutputPotential can be filtered; compare counts, not peak equality'
        elif c=='IaF':
            first_link='reset'
            description='EL vs VReset at start; latch uses strict < while reset reaches equality'
        elif gap>.0005:
            first_link='initial contributions'
            description='±1 start in native channels versus assigned rest or reset. Then sequential Euler and event timing'
        else:
            first_link='synapse and sequential Euler'
            description='timing hypothesis. Inspect Elements and grid controls'
        reasons.append([tag,c,hz,first_link,description,f['first_above_0.0005au_ms'],gap,nv['prestimulus_events'],ev['prestimulus_events'],nv['count'],ev['count'],r['match']])
    table('Results/Discrepancy-Causes','group case Hz first_element mechanism_or_hypothesis first_poststimulus_above_0.0005au_ms initial_gap_au native_before ref_before native_count ref_count match',reasons)
    # The 2015 publication gives two interpretations of the ordinate of Fig. 7.
    sizes=[]
    for n in range(1,7):
        group='SizeA' if n<=3 else 'SizeB'
        for method in ('PulseLib','NArticleNeuron'):
            m=ix[group,'L'+str(n),'4000',method]
            times=[float(v) for v in m['events_ms'].split(';') if v and 0<=float(v)<100]
            isi=np.diff(times)
            sizes.append([n,method,len(times),1000/isi.mean() if len(isi) else None,10*len(times),times[0] if times else None,
                          {1:7,2:5,3:4,4:3,6:2}.get(n),m['count']])
    table('Results/Size-2015','Ns implementation count_first_100ms reciprocal_ISI_Hz count_over_100ms_Hz first_ms approximate_ordinate_if_count count_whole_trial',sizes)
    report=[]
    for fig in ('Fig5','Fig6','Fig7','Fig8'):
        for freq in (2000,4000,8000,16000,32000):
            part=[r for r in b if r['group'].startswith(fig) and r['hz']==str(freq)]
            if not part:continue
            def values(k):return [abs(float(r[k])-float(r['paper_estimate'])) for r in part if r[k] and r['paper_estimate']]
            x=values('native');y=values('reference')
            report.append([fig,freq,'ms' if fig=='Fig8' else 'model_unit',len(x),len(y),max(x,default=''),max(y,default=''),sum(r['match']=='True' for r in part)])
    table('Results/Figure-Errors','figure Hz unit native_valid reference_valid native_max_abs reference_max_abs matched_pairs',report)
    for r in report:
        if r[1]==8000:print(r)
    # Raw per-figure controls for distinguishing level vs event.
    detail=rows('Reference-Neuron/Python-Check.csv')
    for fig in ('Fig5','Fig6','Fig7','Fig8'):
        print('python',fig,max(float(v['abs_difference']) for v in detail if v['group'].startswith(fig)))
    print('repeat pairs',len(first),'sizes',sizes[::2])
if __name__=='__main__':scientific()

"""Verify TC property semantics against the scalar update and all observed steps."""
from synapse_timing import path,store,blobs,read,write,modes,Path,sys,sha,methods,re
import csv,math

def inventory():
    records=[r for r in read('Reset-History') if r['file']==path]
    objects=blobs(store,[row[key] for row in records for key in ('before','after')])
    def classify(lines):
        if not lines:return ['absent']*3
        blocks=methods(b'\n'.join(lines))
        code=[re.sub(rb'\s+',b'',re.sub(rb'//[^\n]*',b'',x)).split(b'{',1)[1] for x in blocks]
        result=[]
        for k,b in zip([b'SecretionTC',b'DissociationTC'],code):
            if b==b'if(value<=0)returnfalse;Ready=false;returntrue;}':result.append('rebuild')
            else:
                assert b==b'if(value<=0)returnfalse;if(TimeStep!=0)V'+k+b'=value*TimeStep;returntrue;}',b
                result.append('refresh')
        flags=[b'V'+k+b'=' in code[2] for k in (b'SecretionTC',b'DissociationTC')]
        assert flags[0]==flags[1]
        return result+['refresh' if flags[0] else 'no']
    lookup={k:classify(v) for k,v in objects.items()}
    keys='commit date witness relation index parent before after'.split()
    output=[]
    for row in records:
        a,b=[lookup[row[k]] for k in ['before','after']]
        output.append([*[row[k] for k in keys],*a,*b,a!=b,row['subject']])
    assert len(records)==55 and len(lookup)==31
    write('Timing-History',' '.join(keys)+' old_rise old_decay old_reset rise decay reset changed subject',output)
    print(len({x[0] for x in output}),len(output),len(lookup)-1)

def verify(root):
    inventory()
    combined=[];response=[];limits=[];repeated=[]
    state_header=None
    for version in [*modes,'Final']:
        for case in ('constant','change','limits'):
            a,b=[root/version/k/case for k in ('1','2')]
            assert (a/'timing.tsv').read_bytes()==(b/'timing.tsv').read_bytes()
            assert (a/'program.sha256').read_bytes()==(b/'program.sha256').read_bytes()
            sig=sha((a/'timing.tsv').read_bytes())
            with (a/'timing.tsv').open(newline='') as f:rows=list(csv.DictReader(f,delimiter='\t'))
            repeated.append([version,case,len(rows),(a/'program.sha256').read_text(),sig,True])
            if case=='limits':
                assert len(rows)==8
                for r in rows:
                    assert r['rejected']==r['unchanged']==str(int(version=='Final' or r['value'] in ('negative','zero')))
                    if r['rejected']=='1':assert r['ready']=='1'
                    limits.append([version,*r.values()])
                continue
            if state_header is None:state_header=list(rows[0])
            assert len(rows)==160 and list(rows[0])==state_header
            rise=.001;decay=.005
            for cycle,hz in enumerate((2000,20000,8000,2000)):
                subset=[r for r in rows if int(r['cycle'])==cycle]
                rho=0.
                errors=[];gs=[];first=None;rebuild=[]
                assert len(subset)==hz//200
                for i,r in enumerate(subset,1):
                    assert int(r['tick'])==i and int(r['hz'])==hz and int(r['ready_after'])==1
                    if case=='change':
                        if i==2:rise=.001 if cycle%2 else .002
                        if i==hz//1000+1:decay=.005 if cycle%2 else .003
                    assert float(r['rise_s'])==rise and float(r['decay_s'])==decay
                    u=float(r['input'])
                    assert u==float(i<=hz//1000),(cycle,i,u)
                    rho+=(u-rho)/(hz*(rise if u else decay))
                    g=rho/2.e7
                    x=float(r['state']);y=float(r['conductance_S'])
                    assert math.isfinite(x) and math.isfinite(y)
                    errors.append(abs(x-rho));gs.append(abs(y-g))
                    if first is None and (errors[-1]>1e-14 or gs[-1]>1e-21):first=i
                    if r['ready_before']=='0':rebuild.append(i)
                    combined.append([version,case,*r.values(),rho,g])
                if version in ('Final','Parallel') or (version=='Current' and case=='constant'):
                    assert not rebuild and not first,(version,case,cycle,first)
                if case=='change' and version=='Current':assert rebuild==[2,hz//1000+1] and first==2
                if cycle==1 and case=='constant' and version in ('Base','Decay','Both'):assert first==1
                response.append([version,case,cycle,hz,len(subset),len(rebuild),first,max(errors),max(gs),
                                 subset[0]['state'],subset[1]['state'],subset[hz//1000]['state'],first is None])
    write('Timing-States','mode case '+' '.join(state_header)+' expected_state expected_S',combined)
    write('Timing-Results','mode case cycle Hz ticks rebuilds first_bad max_state_error max_error_S first second after_pulse pass',response)
    write('Timing-Limits','mode parameter value rejected unchanged ready',limits)
    write('Timing-Repeat','mode case rows exe_sha256 both_tsv_sha256 identical',repeated)
    for case in ('constant','change'):
        for old in (['Parallel','Current'] if case=='constant' else ['Parallel']):
            assert (root/old/'1'/case/'timing.tsv').read_bytes()==(root/'Final/1'/case/'timing.tsv').read_bytes()
    for version in [*modes,'Final']:
        print(version,*(sum(r[-1] for r in response if r[0]==version and r[1]==k) for k in ('constant','change')),
              sum(int(r[3]) for r in limits if r[0]==version))

if __name__=='__main__':verify(Path(sys.argv[1]))

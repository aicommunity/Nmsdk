"""Validate the complete S4 matrix with exact stimulus settings and release clocks."""
from midpoint import batches,prepare,trace,out,load,read,save,setp,table,digest,Path,np,hashlib,sys
from midpoint_results import readrows
from native import execute

def validate(records,runs):
    assert len(records)==72 and len(runs)==36
    for row in records:
        assert all(float(v)==0 for v in row[4:-2]),row
        assert row[-2:]==['True','True'],row
    for row in runs:
        assert float(row[4])==float(row[5]) and float(row[8])<1.e-10,row

def run(base,app):
    base.mkdir(parents=True)
    records=[];runs=[]
    version=digest(app)
    original={(r['group'],r['case'],int(r['cpp_Hz']),r['implementation']):r
              for r in readrows(out/'Comparison.csv') if r['stage']=='4'}
    for hz in (16000,32000):
        for b in batches:
            group=b['group']
            first={}
            start=b['cases'][0]['stimulus']['start']
            assert all(c['stimulus']['start']==start for c in b['cases'])
            for trial in (1,2):
                d=base/group/f'{hz}-{trial}'
                prepare(d,b,hz,4)
                p=d/'project.ini'
                tag=b'<MaxCalculationModelTime>'
                raw=p.read_bytes()
                assert raw.count(tag)==1
                p.write_bytes(raw.replace(tag,b'<FractionalModelTime>1</FractionalModelTime>\n\t\t\t'+tag))
                for name in ['Model_00.xml','Parameters_00.xml']:
                    tree=read(d/name)
                    gen=tree.find('Model/Components/PGenerator')
                    old=float(gen.findtext('Parameters/Delay'))
                    setp(gen,Delay=start)
                    save(d/name,tree)
                execute(app,d,['-s','-t',str(b['stop_s']),'-x'],d/'run.log')
                pulse=load(d,'PGenerator.Output')
                assert len(pulse)==round(hz*b['stop_s'])
                err=np.max(abs(pulse[:,1]-np.arange(len(pulse))/hz))
                active=np.flatnonzero(pulse[:,2]>.5)
                edge=pulse[active[0],1]
                width=pulse[active[-1]+1,1]-edge
                assert err<1.e-10 and abs(edge-start)<1.e-10 and abs(width-.001)<1.e-10
                runs.append([group,hz,trial,old,start,edge,width,len(pulse),err,version])
                for c in b['cases']:
                    key=c['id']
                    x=trace(d,c,hz,4)
                    baseline=np.loadtxt(out/f'S4/{group}-{key}-{hz}.csv.gz',delimiter=',',skiprows=1)
                    assert x.shape==baseline.shape
                    delta=np.max(abs(x-baseline),axis=0)
                    sha=hashlib.sha256(x.tobytes()).hexdigest()
                    if trial==1:first[key]=sha
                    else:assert sha==first[key]
                    if trial==2:
                        ok=[original[group,key,hz,k]['response_pass'] for k in ('PulseLib','NArticleNeuron')]
                        records.append([group,key,hz,sha,*delta,*ok])
                        if delta.max()>0:print(key,delta,flush=True)
                print(group,hz,trial,flush=True)
    validate(records,runs)
    table('Results/Midpoint/Clock-Matrix','group case Hz repeated_sha256 end_s relative_ms input native_au level article_au event offset_s on_s off_s original_native_pass original_article_pass',records)
    table('Results/Midpoint/Clock-Inputs','group Hz trial old_delay_s new_delay_s front_s width_s samples max_clock_error_s console_sha256',runs)

if __name__=='__main__':run(*(Path(p).resolve() for p in sys.argv[1:]))

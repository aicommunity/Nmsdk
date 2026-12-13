"""Direct versus stored feedback at fixed Euler step for the 2022 matrix."""
from zero_start import assemble,read,setp,save,capture,description,np,sys,Path,root,events,json,hashlib,gzip,table
from midpoint_results import Stored,process,readrows

base,binpath=map(Path,sys.argv[1:])
folder='FeedbackMatrix'
dest=root/'Results'/folder
dest.mkdir(exist_ok=True)
repeat=[]
hz=32000
for b in json.loads(description.read_text())['batches']:
    group=b['group']
    start=b['cases'][0]['stimulus']['start']
    steps=round(hz*b['stop_s'])
    for mode in ('Stored','Direct'):
        exe=(binpath/(mode+'TestConsole.exe')).resolve(strict=True)
        for trial in (1,2):
            d=base/group/mode/str(trial)
            assemble(d,group,hz,b['cases'],'C2')
            for name in ['Model_00.xml','Parameters_00.xml']:
                tree=read(d/name)
                setp(tree.find('Model/Components/PGenerator'),Delay=round(hz*start)*(1000000//hz)*1e-6)
                save(d/name,tree)
            raw=capture(exe,d,steps,in_memory=True)
            pulse=raw['PGenerator.Output'][:,0]
            t=(raw['tick'][:,0]+1)/hz
            onset,=events(t,pulse)-1/hz
            assert abs(onset-start)<1.e-10 and sum(pulse)==hz//1000
            for c in b['cases']:
                uid=c['id']
                zone='N'+uid+'.LTZone.'
                x=np.column_stack([t,(t-onset)*1000,pulse,raw[zone+'OutputPotential'][:,0],
                                   raw[zone+'Output'][:,0],raw[uid+'.Output'][:,:3]])
                name=f'{group}-{uid}-{hz}.csv.gz'
                prior=np.loadtxt(root/'Results/ZeroStart'/name,delimiter=',',skiprows=1)
                if mode=='Stored' or uid=='IaF':assert np.array_equal(prior,x),(group,uid)
                assert np.array_equal(prior[:,[0,1,2,5,6,7]],x[:,[0,1,2,5,6,7]])
                digest=hashlib.sha256(x.tobytes()).hexdigest()
                repeat.append([group,uid,mode,trial,digest,hashlib.sha256(exe.read_bytes()).hexdigest()])
                if mode=='Direct' and trial==1:
                    with (dest/name).open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as z:
                        np.savetxt(z,x,fmt='%.17g',delimiter=',',header='end_s,relative_end_ms,input,native_au,level,reference_au,event,offset_s',comments='')
                if trial==2:assert repeat[-1][4:]==repeat[-1-len(b['cases'])][4:]
        print(group,mode,flush=True)
pairs=[]
process(Stored(),[],pairs,[],folder,hz)
old=readrows(root/'Results/ZeroStart/Comparison.csv')
assert len(pairs)==len(old)==72 and len(repeat)==144
for a,r in zip(pairs,old):
    assert [str(v) for v in a[:5]]==list(r.values())[:5]
    if a[4]=='NArticleNeuron':
        assert [str(v) if v is not None else '' for v in a]==list(r.values())
table('Results/'+folder+'/Comparison',' '.join(old[0]),pairs)
table('Results/'+folder+'/Repeat','group cell build trial numeric_sha256 console_sha256',repeat)

def get(path,stage=None):
 return {(r['group'],r['case']):r for r in readrows(root/'Results'/path/'Comparison.csv') if r['implementation']=='PulseLib' and (not stage or (r['stage']==stage and r['cpp_Hz']=='32000'))}
old=get('ZeroStart')
new=get('FeedbackMatrix')
mid=get('Midpoint','4')
def check(r):
 return [r['pre_matlab']==r['pre_cpp'],r['matlab_count']==r['cpp_count'],abs(float(r['delta_peak_au']))<=.0005,
         int(r['matlab_count'])==0 or bool(r['delta_first_ms']) and abs(float(r['delta_first_ms']))<=.25,
         int(r['matlab_count'])<2 or bool(r['delta_frequency_pct']) and abs(float(r['delta_frequency_pct']))<=1]
rows=[]
for k in old:
 for label,data in [('Stored',old),('Direct',new),('S4',mid)]:
  r=data[k]
  checks=check(r)
  assert all(checks[1:])==(r['response_pass']=='True')
  rows.append([*k,label,*checks,all(checks)])
table('Results/FeedbackMatrix/Criteria','group cell method pre count peak latency frequency all',rows)

"""Taylor convergence on the exact text of the measured 35 ms input."""
from open_decimal import (D,localcontext,motor,block,simulate,Path,folder,read_rows,directory,table,
    np,assess,stats,time,sys,hashlib)
from open_response import inputs


def run(base):
    src=block()['cases'][1]['properties']
    protocols=[('D',64,36,125,50),('E',80,42,100,65)]
    measurements=read_rows(folder/'Decimal.csv')
    records=[];states={};comparison=[];first=[]
    def load(uid,digest):
        text=(base/(uid+'.txt')).read_bytes()
        assert hashlib.sha256(text).hexdigest()==digest
        return [D(t) for t in text.decode().splitlines()]
    for row in measurements:states[row['id']]=load(row['id'],row['times_sha256'])
    # Reuse only results matching the recorded protocol and exact bytes.
    prior=folder/'Refined-Decimal.csv'
    saved={r['id']:r for r in read_rows(prior)} if prior.is_file() else {}
    jobs=[(fmt,*q) for fmt in ['text','double'] for q in protocols]
    jobs.append(('double','F',100,54,100,82))
    for fmt,name,p,k,dt,e in jobs:
        uid='11-'+fmt+'-'+name
        if uid in saved and (base/(uid+'.txt')).is_file():
            row=saved[uid]
            assert list(row.values())[:7]==list(map(str,[uid,11,fmt,p,k,dt,e]))
            states[uid]=load(uid,row['times_sha256'])
            records.append(list(row.values()))
            continue
        start=time.monotonic()
        q=motor(11,fmt=='double')
        with localcontext() as ctx:
            ctx.prec=p
            times,runinfo=simulate(q,src,k,D(dt)/1000000,D(10)**-e)
        text=''.join(str(t)+'\n' for t in times).encode()
        (base/(uid+'.txt')).write_bytes(text)
        checksum=hashlib.sha256(text).hexdigest()
        records.append([uid,11,fmt,p,k,dt,e,*runinfo,(len(times)+1)//2,checksum])
        states[uid]=load(uid,checksum)
        print(uid,runinfo,(len(times)+1)//2,round(time.monotonic()-start,1),flush=True)
    table(directory+'/Refined-Decimal','id RelTolExponent input digits order max_step_us root_digits steps cuts halvings max_last_term rises times_sha256',records)
    prefix='11-text-'
    pairs=[(prefix+a,prefix+b) for a,b in zip('BCDE','ABCD')]+[(prefix+'E',u) for u in states if u not in [prefix+'E',prefix+'D']]
    pairs.extend([('11-double-E','11-double-D'),('11-double-E','11-double-B'),('11-double-F','11-double-E')])
    for ref,uid in pairs:
        for i,edge in enumerate(['rise','fall']):
            x,y=states[ref][i::2],states[uid][i::2]
            comparison.append([ref,uid,edge,*assess(np.array(list(map(float,x))),np.array(list(map(float,y))),.15,14.5)])
            with localcontext() as ctx:
                ctx.prec=100
                d=[abs(a-b) for a,b in zip(x,y)]
                for tol in ['1e-35','1e-25','1e-15','1e-9','0.00025']:
                    j=next((j for j,z in enumerate(d) if z>D(tol)),None)
                    first.append([ref,uid,edge,tol,len(x),len(y),str(max(d)),j+1 if j is not None else '',
                                  str(x[j]) if j is not None else '',str(y[j]) if j is not None else ''])
    q=np.array(list(map(float,states[prefix+'E'][::2])))
    for name,sim in inputs().items():
        comparison.append([prefix+'E',name,'rise',*assess(q,sim['Renshaw'][0],.15,14.5)])
    q=np.array(list(map(float,states['11-double-E'][::2])))
    comparison.append(['11-double-E','ode11','rise',*assess(q,inputs()['ode11']['Renshaw'][0],.15,14.5)])
    q=np.array(list(map(float,states['11-double-F'][::2])))
    comparison.append(['11-double-F','ode11','rise',*assess(q,inputs()['ode11']['Renshaw'][0],.15,14.5)])
    table(directory+'/Refined-Comparison','reference other edge '+stats,comparison)
    table(directory+'/Refined-Error','reference other edge threshold_s count1 count2 max_common_index_s index time1_s time2_s',first)
    for r in first:
        if r[3]=='0.00025' and r[2]=='rise':print(*r[:6],float(r[6]),r[7])
if __name__=='__main__':run(Path(sys.argv[1]))

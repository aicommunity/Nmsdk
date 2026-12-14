"""Separate MATLAB recording, text export and conversion to binary64."""
import struct,hashlib,time,gzip,sys
from open_decimal import D,localcontext,simulate,block,folder,read_rows,directory,table,Path,np,assess,stats,dest

def extract(src):
    rows=read_rows(src)
    signed=read_rows(dest/'Open35-Repeat.csv')
    assert set(r['signal'] for r in signed)==set(r['signal'] for r in rows) and len(signed)==6
    edges={};report=[]
    for rec in signed:
        name=rec['signal']
        data=[r for r in rows if r['signal']==name]
        edge=[];by_text=[];by_float=[];conversion=[]
        with gzip.open(dest/'Signals'/rec['series']/(name+'.csv.gz'),'rb') as f:
            assert hashlib.file_digest(f,'sha256').hexdigest()==rec['first_sha256']==rec['second_sha256']
            f.seek(0)
            last=0
            for i,line in enumerate(f,1):
                s,u=line.decode().strip().split(',')
                value=int(D(u))
                assert value in (0,1) and value==D(u)
                if value==last:continue
                last=value
                a=data[len(edge)]
                assert i==int(a['index']) and int(a['level'])==value
                y,=struct.unpack('>d',bytes.fromhex(a['bits']))
                assert y==float(a['time_s'])
                exact=D.from_float(y)
                approx=D.from_float(float(s))
                edge.append((exact,D(value)))
                by_text.append(abs(exact-D(s)))
                by_float.append(abs(exact-approx))
                conversion.append(abs(approx-D(s)))
        assert len(edge)==len(data) and all(int(a['samples'])==i for a in data)
        edges[name]=edge
        report.append([name,i,len(data),sum(bool(z) for z in by_text),str(max(by_text)),
            sum(bool(z) for z in by_float),str(max(by_float)),str(max(conversion))])
    assert edges['b00004p001']==edges['b00005p001'] and edges['b00002p001']==edges['b00003p001']
    assert len(edges['b00004p001'])==1256
    table(directory+'/Export-Precision','signal samples edges diff_text max_text_s diff_float max_float_s max_parse_s',report)
    return edges

def run(base,src):
    with localcontext() as ctx:
        ctx.prec=90
        edges=extract(src)
    archive=folder/'MAT-Edges.csv.gz'
    with archive.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as z:z.write(src.read_bytes())
    params=block()['cases'][1]['properties']
    series={'MATLAB':[t for t,x in edges['b00002p001']]}
    for r in read_rows(folder/'Refined-Decimal.csv'):
        if r['id'].endswith('-E'):
            raw=(base/(r['id']+'.txt')).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==r['times_sha256']
            series[r['id']]=list(map(D,raw.decode().splitlines()))
    runs=[];tests=[];details=[]
    for tag,p,k,dt,e in [('D',64,36,125,50),('E',80,42,100,65)]:
        uid='11-mat-'+tag
        start=time.monotonic()
        with localcontext() as ctx:
            ctx.prec=p
            result,info=simulate(edges['b00004p001'],params,k,D(dt)/1000000,D(10)**-e)
        text=''.join(str(t)+'\n' for t in result).encode()
        (base/(uid+'.txt')).write_bytes(text)
        checksum=hashlib.sha256(text).hexdigest()
        runs.append([uid,11,'mat',p,k,dt,e,*info,(len(result)+1)//2,checksum])
        series[uid]=result
        print(uid,info,(len(result)+1)//2,round(time.monotonic()-start,1),flush=True)
    ref='11-mat-E'
    for name in series:
        if name==ref:continue
        for i,edge in enumerate(['rise','fall']):
            x,y=series[ref][i::2],series[name][i::2]
            tests.append([ref,name,edge,*assess(np.array(list(map(float,x))),np.array(list(map(float,y))),.15,14.5)])
            with localcontext() as ctx:
                ctx.prec=90
                d=[abs(a-b) for a,b in zip(x,y)]
                first=next((j for j,z in enumerate(d) if z>D('0.00025')),None)
                details.append([ref,name,edge,len(x),len(y),str(max(d)),first+1 if first is not None else '',
                    str(x[first]) if first is not None else '',str(y[first]) if first is not None else ''])
    table(directory+'/MAT-Decimal','id RelTolExponent input digits order max_step_us root_digits steps cuts halvings max_last_term rises times_sha256',runs)
    table(directory+'/MAT-Comparison','reference other edge '+stats,tests)
    table(directory+'/MAT-Error','reference other edge count1 count2 max_common_index_s index time1_s time2_s',details)
    print(*(s[:5] for s in details if s[2]=='rise'))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))

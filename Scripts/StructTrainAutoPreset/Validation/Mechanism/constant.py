"""Post hoc control. Same recommended lengths and physical target, fixed S per input."""
from analyze import keys,root,unit,work,metrics,graphs,shape,table,rows,dst,json,zipfile
from run_matrix import run,ThreadPoolExecutor

def control(key):
    d=[int(x[7]) for x in rows(root/f'{key}-C-DS/recommend.csv')]
    params={'DendriteLength':' '.join(map(str,d)),'NumSynapse':'8 8 8 8 1',
            'InitialSomaPotential':'0.01578144118389202 '*4+'0'}
    run('Joint',key,'A','fixed8',patch=params)
    p=work/'Joint'/f'{key}-A-fixed8'
    r=metrics(p,unit)
    g=graphs(p)[0]
    assert shape(g)==dict(D=d,S=[8]*4+[1])
    for x in g:
        if x[1]==x[2] and x[0]<5:
            assert x[9::2]==[86e6]+[1e9]*7 and x[4]==unit
    return dict(pattern=key,iterations=r['iterations'],state=r['state'],time=r['train_s'],
                max_ms=r.get('max_ms'),rel_error=r.get('unit',{}).get('relmax'),spike=r.get('spike'),
                D=r['final']['D'],S=r['final']['S'])

if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:results=list(pool.map(control,keys))
    table(dst/'fixed8.csv',results)
    with zipfile.ZipFile(dst/'fixed8.zip','w',zipfile.ZIP_DEFLATED) as z:
        for folder in (work/'Joint').glob('*-A-fixed8'):
            for f in folder.iterdir():
                if f.suffix in ('.csv','.json'):z.write(f,folder.name+'/'+f.name)

"""Validate NPac accumulation, ragged coefficients and state on a rejected update."""
from rest_outputs import project,Path,sys,exe,execute,os,sha,csv,write

def run(d):
    project(d,8000,'original')
    file=d/'out.tsv'
    env=dict(os.environ,NMSDK_EDUCATION_PROBE=str(file),
             NMSDK_EDUCATION_HZ='8000',NMSDK_EDUCATION_PAC='1')
    execute(exe,d,[],d/'console.log',env)
    with file.open(encoding='utf-8-sig') as f:rows=list(csv.reader(f,delimiter='\t'))
    assert len(rows)==14 and all(row[-1]=='1' for row in rows[1:])
    version=sha(exe.read_bytes())
    write('Array-Parameters',' '.join(rows[0])+' console_sha256',[row+[version] for row in rows[1:]])
    print('NPac',len(rows)-1,'checks passed')

if __name__=='__main__':run(Path(sys.argv[1]).resolve())

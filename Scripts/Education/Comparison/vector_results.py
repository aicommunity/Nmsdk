"""Collect isolated template build outcomes and unmodified GoogleTest results."""
from pathlib import Path
import json,sys,subprocess,hashlib
from vector_audit import revisions,base,nmsdk
from history import write

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def run(target,binaries,prefix):
    target.mkdir(parents=True,exist_ok=False)
    report=[]
    for mode in ('before','current'):
        log=(base/(mode+'.log')).read_text(encoding='utf8',errors='replace')
        assert all('error C2039' in line and 'MVector<double,3>' in line for line in log.splitlines() if 'error C2039' in line)
        assert all(('error C2039: '+repr(field)) in log for field in ('x','y','z'))
        report.append([mode,revisions[mode],sha(base/(mode+'.h')),'','compile','MVector<double,3>','C2039'])
    for mode in ('parallel','final','matrix'):
        program=(binaries/(prefix+'VectorAudit_'+mode+'.exe')).resolve()
        result=(target/(mode+'.json')).resolve()
        with (target/(mode+'.log')).open('wb') as f:
            status=subprocess.run([program,'--gtest_output=json:'+str(result)],cwd=program.parent,stdout=f,
                stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        data=json.loads(result.read_text(encoding='utf8'))
        assert data['tests']>0 and data['disabled']==0 and status.returncode==int(data['failures']>0)
        codehash=sha(base/(mode+'.cpp' if mode=='matrix' else mode+'.h'))
        revision=revisions.get(mode,nmsdk if mode=='matrix' else 'work/nm-education')
        binary=sha(program)
        for suite in data['testsuites']:
            for t in suite['testsuite']:
                assert t['status']=='RUN'
                passed=not t.get('failures')
                report.append([mode,revision,codehash,binary,suite['name'],t['name'],'pass' if passed else 'fail'])
                if not passed:print(mode,suite['name'],t['name'],flush=True)
        print(mode,data['tests'],data['failures'],flush=True)
    write('Vector-Tests','version source code_sha256 exe_sha256 suite test result',report)
    for row in report:
        if row[0] in ('final','matrix') or row[4]=='MVectorStream':assert row[-1]=='pass',row

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3] if len(sys.argv)>3 else '')

"""D347/A285. Open development: count which stages suffice, without test selection."""
from pathlib import Path
import json
import subprocess
import sys
from .packet_family_study import require, read, sha
from .compare_packet_restricted import table


def estimate(root,tmp):
    known=root/'C22/development/bounds25'
    splits={}
    for line in (root/'D341/D342.txt').read_text().splitlines():
        a,b,_,_,_,_,accept,*_=line.split()
        splits[(int(a),int(b))]=int(accept)
    names=['C13','C14','C15','S25-N',*['C'+str(i) for i in range(16,24)]]
    table_rows=[]
    outcomes={}
    for k in names:
        if k=='C23':
            before=read(root/k/'prediction.json')
            job=read(root/k/'D-S/D-S-train.json')
            active=int(before['D-split']['rule'][6])
        else:
            before=read(known/(k+'.json'))
            job=read(known/(k+'-train.json'))
            active=splits[tuple(job['target'][1:3])]
        require(job['train'] and not job['model'] and not job['inputs'] and len(job['calibration'])==16,'open rows only')
        inp=''.join(' '.join(map(str,row))+'\n' for row in [job['target'],*job['calibration']])
        def solve(m):
            if m in before:return before[m]
            proc=subprocess.run([tmp/'check_c21_fit',m],input=inp,text=True,capture_output=True,timeout=240)
            require(proc.returncode in (0,2),'reference')
            return dict(row.split(' ',1) for row in proc.stdout.splitlines())
        d0='accepted' in before['D-S']
        rc='accepted' in before['D-RC']
        if active:
            s=before['D-split'] if k=='C23' else read(root/'D341'/k/'prediction.json')['D-split']
            require(not d0 and 'accepted' in s and s['original']==before['D-S']['training'],'transfer')
        selected=('D-S' if d0 else 'D-split' if active else 'D-RC' if rc else 'D-restore')
        d=solve('D-restore') if selected=='D-restore' else {}
        require(selected!='D-restore' or 'accepted' in d or 'refused' in d,'branch forecast')
        if selected=='D-restore' and 'accepted' not in d:selected='refused'
        ax=solve('A-route')
        stem=int(ax['collision'].split()[0])!=0
        if not stem:require(list(map(float,ax['stem'].split()))==[2.1598832842500046,.019279869369902336],'stem')
        method=('A-route' if stem else 'A-joint') if 'accepted' in ax else 'refused'
        extra=int(ax['search'].split()[-1])
        table_rows.append([k,*job['target'][1:3],int(d0),int(active),int(rc),selected,
                 int('accepted' in before['A-S']),int('accepted' in before['A-RC']),int(stem),extra,method])
        outcomes[k]=dict(d=selected,a=method,additional_D=d,route=ax)
    table(table_rows,tmp/'requirements.csv','case second third D-S transfer D-RC first_D A-S A-RC stem_changed edits first_A'.split())
    return outcomes


if __name__=='__main__':
    print(json.dumps(estimate(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,allow_nan=False,indent=2))

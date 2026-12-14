"""Index cursor handling in every reachable change of UNet.cpp in the isolated Rdk history."""
import subprocess,sys,re
from campaign import table

def run(repo):
    def git(*args):
        return subprocess.check_output(['git','-C',repo,'--no-lazy-fetch',*args])
    data=git('log','--all','--full-history','-m','--raw','--no-abbrev','--no-renames',
             '--format=%H %cs','--','*UNet.cpp').decode()
    rows=[];seen=set();blobs={}
    for line in data.splitlines():
        if not line:continue
        if not line.startswith(':'):
            rev,date=line.split()
            continue
        meta,path=line.split('\t',1)
        if path.split('/')[-1]!='UNet.cpp':continue
        old,new=meta.split()[2:4]
        if (rev,path,old,new) in seen:continue
        seen.add((rev,path,old,new))
        def status(blob):
            if not blob.strip('0'):return 'absent'
            if blob not in blobs:
                body=git('cat-file','blob',blob)
                m=re.search(rb'bool\s+UNet::LoadComponentProperties\s*\(.*?\n\}',body,re.S)
                result='not found'
                if m:
                    sel=[x.strip() for x in m[0].splitlines() if b'SelectNode("Components")' in x]
                    result=' | '.join(x.decode('ascii',errors='replace') for x in sel) or 'inspect'
                blobs[blob]=result
            return blobs[blob]
        rows.append([rev,date,path,old,new,status(old),status(new)])
    table('Results/NEU12/UNet-History','revision date path before after previous_cursor current_cursor',rows)
    print(len(rows),'changes',len(blobs),'blobs',set(blobs.values()))
if __name__=='__main__':run(sys.argv[1])

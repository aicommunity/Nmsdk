"""Re-read raw controls in native model units. Never scale elapsed time."""
from campaign import *
import gzip
def baseline(base):
    ms=[]
    for b in json.loads(spec.read_text())['batches']:
        group=b['group']
        for c in b['cases']:
            for hz in b['frequency_hz']:
                for trial in (1,2):
                    folder=base/group/f'{hz}-{trial}'
                    if not (folder/'verified.json').exists():continue
                    x,a,r,delta=traces(folder,c,hz,group)
                    for name,stats,cols in [('PulseLib',a,[0,1,2,3,4]),('NArticleNeuron',r,[0,1,2,5,6,7])]:
                        ms.append([group,c['id'],hz,trial,name,*stats,hashlib.sha256(x[:,cols].tobytes()).hexdigest()])
    assert len(ms)>0
    table('Results/Before-Init','group case hz trial implementation peak_au peak_time_ms count first_ms frequency_Hz final_au prestimulus_events events_ms sha256',ms)
    for p in (root/'Results/Traces').glob('Reflex-*.csv.gz'):
        data=gzip.decompress(p.read_bytes())
        updated=data.replace(b'motor_V',b'motor_au').replace(b'renshaw_V',b'renshaw_au')
        if updated!=data:p.write_bytes(gzip.compress(updated,mtime=0))
    print(len(ms))
if __name__=='__main__':baseline(Path(sys.argv[1]))

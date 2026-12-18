from collect import out,work,keys,base,save,json,csv,table
from pathlib import Path
import statistics

def comparison(labels):
    archive=json.loads((base/'reference.json').read_text(encoding='utf8'))['archive']['cold']
    trace={r['key']:r for r in json.loads((out.parent/'traces.json').read_text(encoding='utf8'))}
    records={l:json.loads((out/l/'results.json').read_text()) for l in labels}
    def vec(x):
        return ' '.join(map(str,x))
    hist=[]
    for k in keys:
        v=[x for x in archive if str(x['id'])==k and x['kind']=='learner']
        h=trace[k]
        current=next(x for x in records['II'] if x['key']==k and x['mode']=='A')
        hist.append([k,statistics.median(r['iterations'] for r in v) if v else None,h['iterations'],current['iterations'],
                     vec(v[0]['dendrites']) if v else None,vec(v[0]['synapses']) if v else None,vec(h['dendrites']),vec(h['synapses']),
                     vec(current['final']['D']),vec(current['final']['S'])])
    save(work/'archive.json',hist)
    table(out/'history.csv',[dict(zip('key archive_median old_iter new_iter archive_D_r1 archive_S_r1 old_D old_S new_D new_S'.split(),r)) for r in hist])
    phys=[]
    for l in labels:
        with (out/l/'dendrites.csv').open(encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                raw=[l,r['key'],r['mode']]
                for col in 'rep input proposed_D proposed_S accepted proposed_T start_R start_C end_R end_C'.split():
                    raw.append(float(r[col]) if r[col] else None)
                for col in ['R_syn','weights']:
                    vals=json.loads(r[col])
                    raw.extend([min(vals),max(vals)])
                for col in ['edits_D','edits_S','proposed_R','proposed_C']:
                    raw.append(float(r[col]) if r[col] else None)
                phys.append(raw)
    save(work/'physics.json',phys)
    return hist

if __name__=='__main__':comparison(['I','II','III'])

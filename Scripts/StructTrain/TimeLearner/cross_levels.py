"""A281. Swap only the two measured decision levels on each known task."""
from pathlib import Path
import json
import subprocess
import sys
from .compare_link import compare
from .packet_family_study import require, sealed, training_controls, read


def disentangle(root,tmp):
    record=compare(root,tmp)
    for task in ('C16','C22'):
        _,d,_=sealed(root/task)
        ref=record[task]
        cal=[q for q in d.calibration if q.ticks!=d.target.ticks]
        panel=[d.target,*training_controls(d.target.ticks),*cal,*d.test]
        require(len(panel)==57,'panel length')
        x=read(root/task/'A-S/training.json')['evidence']['request']
        for k in ('structural','synchronous'):
            value=ref[k]
            paths=list(x['unit_links'])
            paths[1]=value['length']
            for j in ('structural','synchronous'):
                level=ref[j]['threshold']
                spec=[*paths,x['gain'],x['turn_on'],level]
                inp=''.join(' '.join(map(str,row))+'\n' for row in [spec,*[t.ticks for t in panel]])
                out=subprocess.check_output([tmp/'replay_c18_axon'],input=inp,text=True,timeout=240)
                lines=[line.split() for line in out.splitlines()]
                require(len(lines)==57 and all(len(line)==10 for line in lines),'insufficient output')
                peaks=[float(line[1]) for line in lines]
                ticks=[int(line[0]) for line in lines]
                other=[i for i in range(24,57) if panel[i].ticks!=panel[0].ticks]
                require(len(other)==32,'test assignment')
                false=[panel[i].ticks for i in other if ticks[i]>=0]
                strongest=max(other,key=peaks.__getitem__)
                if k==j:
                    require([ticks[0]]==value['target'] and false==value['fp'] and
                            abs(peaks[0]-peaks[strongest]-value['free_gap'])<1e-12,'native decisions')
                value['level_'+j]=dict(first=ticks[0],target=peaks[0],false=false,
                    learning_foils=sum(t>=0 for t in ticks[1:8]),
                    calibration_foils=sum(t>=0 for t in ticks[8:24]),
                    lower=max(peaks[1:24]),strongest=peaks[strongest],
                    negative_margin=level-peaks[strongest],positive_margin=peaks[0]-level)
    return record


if __name__=='__main__':
    print(json.dumps(disentangle(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))

"""Layer by layer replay on M40. Never replace a missing event by a teacher tick."""
from design import routes, episodes
from net import paths_key
from levels import inputs
from replay import Replay
from run import read
import sys


class Queue:
    def __init__(self):
        self.items={}
        self.calls=0

    def add(self,m,x):
        key=paths_key(m["paths"])
        item=(m["theta"],tuple((a,tuple(ts)) for a,ts in sorted(x.items())))
        self.items.setdefault(key,{})[item]=None
        self.calls+=1
        return key,item

    def verify(self,action,group):
        replay=Replay(action,group)
        for i,(paths,entries) in enumerate(self.items.items()):
            # Include all silent ports in the same fixed input schema.
            ports=sorted({a for th,x in entries for a,ts in x})
            seq=[]
            for j,(th,x) in enumerate(entries):
                lines={a:[] for a in ports}
                lines.update({a:list(ts) for a,ts in x})
                seq.append((f"row{j:04}",th or 1.,lines))
            label=f"cell{i:03}"
            outputs=replay.measure(label,paths,seq)
            if action=="verify":
                assert len(outputs)==len(seq)
                for k,entry in zip(outputs,entries,strict=True):
                    entries[entry]=outputs[k]
            if i==0 or i==len(self.items)-1:
                replay.measure(label+"-cold",paths,seq[:4])
        replay.close()

    def ticks(self,indices):
        return [self.items[k][x] for k,x in indices]


def run(action,group,records):
    queue=Queue()
    events=[]
    for d,teach,test in records:
        network=d["network"]
        lower,upper=network["lower"],network["upper"]
        assert d["accepted"],"additional audit required for an incomplete first family"
        for k,(x,y) in {**teach,**test}.items():
            mask=[queue.add(m,x) for m in lower]
            if lower:
                ticks=d["hidden_train"][k] if k in teach else d["check"][k]["hidden"]
                lines=inputs(lower,ticks)
            else:
                ticks=[]
                lines=x
            responses=[queue.add(m,lines) for m in upper]
            answer=None if k in teach else d["check"][k]["ticks"]
            events.append((mask,ticks,responses,answer,lower,lines))
    queue.verify(action,group)
    if action=="verify":
        for mask,ticks,responses,answer,lower,lines in events:
            actual=[v[0] if v else -1 for v in queue.ticks(mask)]
            assert actual==ticks
            if lower:
                assert inputs(lower,actual)==lines
            if answer is not None:
                assert [v[0] if v else -1 for v in queue.ticks(responses)]==answer


def main(action,group):
    t=routes(group)[0]
    data=read(group,t["i"])
    teach,test={},{}
    records=[]
    for (a,b),stage in zip(episodes(t),data["log"],strict=True):
        teach.update(a)
        test.update(b)
        for d in stage.values():
            records.append((d,teach.copy(),test.copy()))
    run(action,group,records)


if __name__=="__main__":
    main(*sys.argv[1:])

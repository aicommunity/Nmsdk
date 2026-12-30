"""Source and disjoint route groups for progressive acquisition and streams."""
from pathlib import Path
import hashlib
import json
import random
import secrets
import sys
from motion import PORTS

SIZES = dict(dev=6, tune=6, part01=160, part02=160, part03=160, part04=160)


def generate(seed):
    rng = random.Random(seed)
    root = Path("protocol/routes")
    root.mkdir()
    (root/"seed.txt").write_text(str(seed)+"\n")
    used = set()
    for group,n in SIZES.items():
        with (root/(group+".jsonl")).open("x") as f:
            for i in range(1,n+1):
                # Asymmetric spacing distinguishes these routes from U08.
                count = 5 if group=="part03" else 4
                while True:
                    gaps = tuple(rng.randint(52,68) for _ in range(count-1))
                    if gaps[0]!=gaps[-1] and gaps not in used and gaps[::-1] not in used:
                        used.add(gaps)
                        break
                positions=[rng.randint(45,53)]
                for k in gaps:
                    positions.append(positions[-1]+k)
                end=positions[-1]+rng.randint(45,53)
                order=rng.sample(range(count),count)
                t=dict(i=i,positions=positions,end=end,order=order,
                       noise=[rng.choice((-3,-2,-1,1,2,3)) for _ in range(count+2)],
                       ports=rng.sample(PORTS,2))
                print(json.dumps(t,separators=(",",":")),file=f)
    print("disjoint interval patterns",len(used))
    for f in sorted(root.glob("*")):
        print(hashlib.sha256(f.read_bytes()).hexdigest(),f)


def routes(group):
    rows=[json.loads(line) for line in Path("protocol/routes",group+".jsonl").read_text().splitlines()]
    assert [r["i"] for r in rows]==list(range(1,SIZES[group]+1))
    return rows


def pair(t,edge,y,distance=1):
    a,b=edge,(edge+distance)%len(t["positions"])
    return (a,b) if y==1 else (b,a)


def encode(t,positions,onset,jitter=False,offsets=(0,0)):
    # No class or required output is available to this encoder.
    noise=t["noise"] if jitter else [0]*len(t["noise"])
    data={}
    for addr,j,delta in zip(t["ports"],positions,offsets,strict=True):
        data[addr]=[onset+noise[0],onset+t["positions"][j]+noise[j+1]+delta,
                    onset+t["end"]+noise[-1]]
    for ts in data.values():
        assert ts[0]>0 and ts[-1]<780 and all(b-a>20 for a,b in zip(ts,ts[1:]))
    return dict(sorted(data.items()))


def episodes(t):
    groups=[]
    for edge in t["order"]:
        train,test={},{}
        for y,label in ((1,"p"),(-1,"n")):
            pos=pair(t,edge,y)
            k=f"edge{edge:02}"+label
            train[k]=(encode(t,pos,30),y)
            for tag,jitter in (("shift",False),("noise",True)):
                test[k+tag]=(encode(t,pos,80,jitter),y)
        groups.append((train,test))
    return groups


if __name__=="__main__":
    generate(int(sys.argv[1]) if len(sys.argv)>1 else secrets.randbits(256))

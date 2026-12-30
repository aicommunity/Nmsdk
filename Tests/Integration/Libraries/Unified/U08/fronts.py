"""Direct measurement of each input through a single unit relay."""
from pathlib import Path
import json
import sys
from motion import routes, motion, encode_motion, CODES
from active import submit
from physical import NO


def main(action, group):
    dst = Path("work", "native-"+group)
    if action=="prepare":
        dst.mkdir()
    t = routes(group)[0]
    graph = [(a,0,1,1,1) for a in sorted(t["ports"])], NO
    total = 0
    for code in CODES:
        rows = [encode_motion(t,code,motion(t,y,o,r)) for r in (4,5,6)
                for o in (30,80) for y in (1,-1)]
        seq = [(f"sample{i:02}",1.,x) for i,x in enumerate(rows)]
        for label, inputs in [(code,seq),(code+"-cold",seq[:2])]:
            count, signals = submit(action,dst,label,graph,inputs)
            total += count
            for key, _, x in inputs:
                if signals:
                    assert [[k-1 for k in ts] for ts in signals[key]]==list(x.values())
    if action=="verify":
        (dst/"counts.json").write_text(json.dumps(dict(arrivals=total))+"\n")


if __name__=="__main__":
    main(*sys.argv[1:])

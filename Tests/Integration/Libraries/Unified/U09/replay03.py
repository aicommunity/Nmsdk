"""Prespecified subset from the first route of the recombination test."""
from cascade import run
from generalize import FOLDS,PARTS,examples
from design import routes
from run import read
import sys


def main(action,group):
    t=routes(group)[0]
    data=read(group,t["i"])
    records=[]
    for fold in FOLDS:
        a,b=examples(t,fold)
        teach=dict(list(a.items())[:2])
        test={}
        for prefix in PARTS:
            test.update([(k,v) for k,v in b.items() if k.startswith(prefix)][:4])
        for d in data[fold].values():
            records.append((d,teach,test))
    run(action,group,records)


if __name__=="__main__":
    main(*sys.argv[1:])

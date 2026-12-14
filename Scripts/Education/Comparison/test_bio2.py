"""Recompute the stored measurements without running the SDK or writing the archive."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import bio2_summary as summary
import bio2_replay as factory
import bio2_factory as config
from bio2_matrix import root, output, rates, np


def check(name,header,rows):
    with (root/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        stored=csv.reader(f)
        assert next(stored)==header.split()
        for expected,record in zip(stored,rows,strict=True):
            for x,y in zip(expected,record,strict=True):
                if isinstance(y,(float,np.floating)):
                    assert abs(float(x)-y)<1e-13,(name,x,y)
                else:
                    assert x==('' if y is None else str(y)),(name,x,y)


def test_matrix():
    with TemporaryDirectory(dir='.lab') as temp, patch.object(summary,'table',check):
        summary.structure(Path(temp))
        summary.compare()


def test_factory():
    with patch.object(factory,'table',check):
        factory.verify()
    for hz in rates:
        with np.load(output/f'Factory-{hz}.npz') as data:
            x={'PGenerator.Output':data['input']}
            for key in data.files:
                if key=='input':continue
                for index,port in enumerate(['OutputPotential','Output']):
                    x[key+'.LTZone.'+port]=data[key][:,index]
            config.measure(hz,x)


if __name__=='__main__':
    test_matrix()
    test_factory()

"""Replay the supplementary C++ references for coupled cells using the frozen requests."""
from pathlib import Path
import subprocess
import json
import sys
import hashlib
from validate import root, rows, write, sha, sdk
from linked_grid import request

def main(work):
    assert work.is_relative_to(sdk/'.lab') and __debug__
    folder = work / 'pairs'
    folder.mkdir(exist_ok=True,parents=True)
    records = []
    def compare(key, program, data, expected, *args):
        path = sdk/'.lab'/(program+'.exe')
        out = folder/(key+'.txt')
        with out.open('wb') as f:
            subprocess.run([path,*args],input=data,stdout=f,cwd=folder,check=True)
        actual = sha(out)
        assert expected==actual, (key,expected,actual)
        records.append([key,sha(path),expected,actual])
        print(key,actual,flush=True)
    grid = root / 'Results/LinkedCurves/Grid'
    protocol = json.loads((grid/'Pairs.json').read_bytes())['batches'][0]['cases']
    native, = [r for r in rows(grid/'NativeRuns.csv') if r['Hz']=='128000' and r['trial']=='1']
    for pair in ['Six','Long']:
        cells = [next(x for x in protocol if x['id']==pair+side) for side in ['A','B']]
        payload = request(128000,3,cells)
        ref, = [r for r in rows(grid/'ReferenceRuns.csv') if
                (r['Hz'],r['policy'],r['trial'],r['pair'])==('128000','cuts','1',pair)]
        assert hashlib.sha256(payload).hexdigest()==ref['request_sha256']
        compare(pair+'Ref','N02PairTiming',payload,ref['raw_sha256'])
        compare(pair+'Seed','N02PairSeed',b'',native[pair.lower()+'_sha256'],'128000',pair)
    body = root/'Results/BodySeries'
    data, = [x for x in (body/'request.txt').read_bytes().splitlines(keepends=True)
             if x.startswith(b'cuts32000 ')]
    ref, = [r for r in rows(body/'BodyRuns.csv') if r['Hz']=='32000' and r['trial']=='1']
    compare('N05','CoupledCells',data,ref['output_sha256'],'--body')
    write(work/'Paired-References.csv','run program_sha256 original_sha256 current_sha256',records)

if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())

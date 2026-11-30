"""Prepare a new figure edition from published code and unchanged closed P3 data."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import socket
import subprocess


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-commit',required=True)
    args=parser.parse_args()
    assert socket.gethostname().upper()=='AQUA3060'
    assert len(args.root_commit)==40 and all(c in '0123456789abcdef' for c in args.root_commit)
    control=Path(r'C:\Projects\nmsdk-axone-control')
    sdk=Path(r'C:\Projects\nmsdk-axone-timelearner')
    git=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')

    def command(*arguments):
        return subprocess.run([str(git),'-C',str(sdk),*arguments],check=True,capture_output=True).stdout

    command('fetch','--no-recurse-submodules','origin','work/axone_timelearner/10-passive-transfer')
    assert command('cat-file','-t',args.root_commit).strip()==b'commit'
    original=control/'closed-engineering-figures-v20.json'
    raw=original.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='0d30c6c42aeb31f36d4b8b5b268c29805d5cce4276a8c26f9f1487ae27178a14'
    recipe=json.loads(raw)
    assert recipe['native_source_commit']=='9db86b414e900878efb9d8de376d986e8d8aedd5'
    staged=[]
    for entry in recipe['entries']:
        content=command('show',args.root_commit+':'+entry['source'])
        digest=hashlib.sha256(content).hexdigest()
        if entry['role']=='transfer':
            ast.parse(content)
            entry.update(sha256=digest,stage_file='Plot-Server15PassiveTransfer-v7.py')
        else:
            assert digest==entry['sha256']
        path=control/entry['stage_file']
        if path.exists():
            assert path.read_bytes()==content
        else:
            with path.open('xb') as stream:stream.write(content)
        staged.append({'path':str(path),'sha256':digest})
    assert len(recipe['views'])==1 and recipe['expected_total_png']==10
    recipe['views'][0]['output_id']='passive-transfer-full-9db86b41-01-figures-03'
    recipe['figure_source_commit']=args.root_commit
    recipe['replaces_figure_manifest_sha256']='7fd935d7f3c1911b480ebe09ac0b569e6294f8c3aea5af938bfd7b27ea1d0c05'
    recipe['revision_reason']='Place legends outside axes so late measured peaks remain visible; preserve margins and upward positive source pulses. No model rerun.'
    payload=(json.dumps(recipe,ensure_ascii=False,indent=2)+'\n').encode()
    path=control/'closed-engineering-figures-v21.json'
    with path.open('xb') as stream:stream.write(payload)
    result={'kind':'passive_transfer_figure_preparation','completed':True,'model_executed':False,
        'figure_source_commit':args.root_commit,'recipe_sha256':hashlib.sha256(payload).hexdigest(),
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'staged':staged}
    with (control/'passive-transfer-figure-preparation-03.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps(result))


if __name__=='__main__':main()

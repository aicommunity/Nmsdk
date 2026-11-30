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
    original=control/'closed-engineering-figures-v19.json'
    raw=original.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='9f9337deefc5bb9f4ebc18af859f4cb69e5bb33a084ce1c5f386608a8169fa2f'
    recipe=json.loads(raw)
    assert recipe['native_source_commit']=='9db86b414e900878efb9d8de376d986e8d8aedd5'
    staged=[]
    for entry in recipe['entries']:
        content=command('show',args.root_commit+':'+entry['source'])
        digest=hashlib.sha256(content).hexdigest()
        if entry['role']=='transfer':
            ast.parse(content)
            entry.update(sha256=digest,stage_file='Plot-Server15PassiveTransfer-v6.py')
        else:
            assert digest==entry['sha256']
        path=control/entry['stage_file']
        if path.exists():
            assert path.read_bytes()==content
        else:
            with path.open('xb') as stream:stream.write(content)
        staged.append({'path':str(path),'sha256':digest})
    assert len(recipe['views'])==1 and recipe['expected_total_png']==10
    recipe['views'][0]['output_id']='passive-transfer-full-9db86b41-01-figures-02'
    recipe['figure_source_commit']=args.root_commit
    recipe['replaces_figure_manifest_sha256']='6f20115a116119bc1557474edf6c2943e71439caba6167910994109f102db6da'
    recipe['revision_reason']='Preserve all labels with explicit margins and tight saved bounds; show positive source pulses upwards. No model rerun.'
    payload=(json.dumps(recipe,ensure_ascii=False,indent=2)+'\n').encode()
    path=control/'closed-engineering-figures-v20.json'
    with path.open('xb') as stream:stream.write(payload)
    result={'kind':'passive_transfer_figure_preparation','completed':True,'model_executed':False,
        'figure_source_commit':args.root_commit,'recipe_sha256':hashlib.sha256(payload).hexdigest(),
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'staged':staged}
    with (control/'passive-transfer-figure-preparation-02.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps(result))


if __name__=='__main__':main()

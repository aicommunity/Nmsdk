"""Verify published P8 repair contracts and registered source bytes; run no model."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import socket
import subprocess

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH='work/axone_timelearner/87-arbor-fixture-capture'
QUALIFIED='ff48800330ff459b52fc69d779924804d6dfdcea'


def need(value,reason):
    if not value:raise RuntimeError(reason)


def git(repo,*args):
    q=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],capture_output=True)
    need(q.returncode==0,q.stderr.decode(errors='replace')[-2000:]);return q.stdout


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'server15_exact_commit_required')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'fresh_control_output_required')
    prepared=CONTROL/'arbor-fixture-capture-source-01'
    prep=json.loads((prepared/'result.json').read_text(encoding='utf-8-sig'))
    need(prep['analysis_complete'] is True and prep['root_commit']==QUALIFIED,'qualified_source_required')
    git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
    git(ROOT,'merge-base','--is-ancestor',QUALIFIED,a.root_commit)
    git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
    modules={name:git(ROOT,'ls-tree',a.root_commit,name).decode().split()[2] for name in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
    for name in modules:git(ROOT/name,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)

    def blob(name):
        for prefix,head in modules.items():
            if name.startswith(prefix+'/'):return git(ROOT/prefix,'show',head+':'+name[len(prefix)+1:])
        return git(ROOT,'show',a.root_commit+':'+name)

    checked=set()
    for record in prep['contracts']:
        name=record['workspace_path'];raw=blob(name)
        need(raw==(prepared/'generated'/name).read_bytes() and len(raw)==record['bytes'] and
             hashlib.sha256(raw).hexdigest()==record['sha256'],'published_contract_bytes_changed')
        contract=json.loads(raw)
        for source in contract['source_records']:
            data=blob(source['workspace_path']).replace(b'\r\n',b'\n')
            need(len(data)==source['canonical_lf_bytes'] and hashlib.sha256(data).hexdigest()==source['canonical_lf_sha256'],
                 'published_registered_source_changed')
            checked.add(source['workspace_path'])
    need(len(prep['contracts'])==2,'two_contracts_required')
    result=dict(kind='axone_arbor_fixture_publication_verification',schema_version=1,
        root_commit=a.root_commit,qualified_source_commit=QUALIFIED,module_commits=modules,
        published_contracts_checked=2,registered_sources_checked=len(checked),publication_verified=True,
        producer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        models_executed=False,cpp_compiled=False,corrected_native_cases_executed=False)
    with out.open('x',encoding='utf-8') as stream:stream.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps(result));return 0


if __name__=='__main__':raise SystemExit(main())

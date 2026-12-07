from pathlib import Path
import os,json,importlib.util,subprocess
T=Path(os.environ['TEMP']).resolve();D=T/'Jump12-observer-sdk-pair-20261202-controls';assert D.is_dir()and not(D/'preparation.json').exists()
source=D/'git_source_restore.py';spec=importlib.util.spec_from_file_location('observer_offline_restore_r2',source);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);receipts=[]
for stem in['baseline-root','candidate-root','candidate-pulse']:
 projection=json.loads((D/(stem+'.json')).read_bytes());receiver=T/('observer-source-receiver-'+stem+'-20261202-r2');assert not receiver.exists();receipts.append(dict(name=stem,receipt=m.restore_repository(receiver,projection,D)))
root=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');b=json.loads((D/'baseline-root.json').read_bytes())['commit'];c=json.loads((D/'candidate-root.json').read_bytes())['commit'];p=json.loads((D/'candidate-pulse.json').read_bytes())['commit']
def git(*args):return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()
assert git('diff','--name-only',b,c)=='Libraries/Nmsdk-PulseLib'
q=dict(root_parent=git('rev-parse',b+'^'),baseline_root=b,candidate_root=c,candidate_PulseLib=p,source_root_diff_only=['Libraries/Nmsdk-PulseLib'],retained_Bin_snapshot='402867ffcf2b9d6fc145bbe5e16f016e15269054',branches_are_experimental_SDK_snapshots_not_integration_targets=True,local_offline_restore_receipts=receipts,old_packet_source=json.loads((T/'tl-observer-pair-packet-inputs-20261202.json').read_bytes()),previous_preparation_refusal=dict(reason='source_restore_repository_alias',cause='short Windows TEMP spelling differed from resolved canonical receiver path',guard_unchanged=True,any_remote_dispatch=False))
(D/'preparation.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
print(json.dumps(dict(baseline=b,candidate=c,pulse=p,offline_receivers=len(receipts),bytes=sum(p.stat().st_size for p in D.glob('*.pack')))))

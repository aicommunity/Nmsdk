"""Pinned source/input comparability audit on .15; no simulations or training."""
from __future__ import annotations
import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import traceback

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
AX='0f7f2bb4e33810430d3fa6b85685240fca847656';DEN='26980c551bf90c6c1500427bee4e154a30431bc4'
BRANCH='codex/timelearner-owned-json-cifs-20261201'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
PY='Scripts/StructTrain/TimeLearner/'

def need(v,r):
    if not v:raise RuntimeError(r)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*args,payload=None):
    q=subprocess.run([GIT,'-C',str(repo),*args],capture_output=True,input=payload,timeout=120)
    need(q.returncode==0,q.stderr.decode(errors='replace')[-2500:]);return q.stdout
def bits(v):return [struct.pack('!d',float(x)).hex() for x in v]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--axone-root',default=AX);p.add_argument('--dendritic-root',default=DEN)
    p.add_argument('--cached-only',action='store_true',help='Use verified Git objects without any network fetch.')
    p.add_argument('--additional-dendritic-source',action='append',default=[])
    a=p.parse_args();ax=a.axone_root;den=a.dendritic_root
    need(socket.gethostname().upper()=='AQUA3060','server15_only');sys.dont_write_bytecode=True
    os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'fresh_comparability_audit');out.mkdir()
    result=dict(kind='axone_dendritic_source_comparability_audit',schema_version=1,analysis_complete=False,
        producer_sha256=sha(Path(__file__).read_bytes()),axone_root=ax,dendritic_root=den,models_executed=False,
        actual_modern_dendritic_primary_archives_reaudited=False,matched_benchmark_completed=False)
    try:
        if not a.cached_only:git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        for commit in (ax,den):
            need(len(commit)==40 and all(c in '0123456789abcdef' for c in commit),'exact_full_root_commit_required')
            need(git(ROOT,'rev-parse',commit+'^{commit}').decode().strip()==commit,'root_commit_identity')
        modules={label:{m:git(ROOT,'ls-tree',commit,m).decode().split()[2] for m in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
            for label,commit in (('axone',ax),('dendritic',den))}
        for module,head in modules['dendritic'].items():
            if not a.cached_only:git(ROOT/module,'fetch','--quiet','origin',head)
            need(git(ROOT/module,'rev-parse',head+'^{commit}').decode().strip()==head,'module_commit_identity')
        records=[]
        def blob(repo,commit,name,label):
            raw=git(repo,'show',commit+':'+name)
            records.append(dict(domain=label,commit=commit,path=name,bytes=len(raw),sha256=sha(raw)))
            return raw
        source=out/'dendritic-parser';source.mkdir()
        for name in ('phasea_matrix.py','model_identity.py','native_evidence.py'):
            raw=blob(ROOT,den,PY+name,'dendritic_root');path=source/(PY+name);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        sys.path.insert(0,str(source));matrix=importlib.import_module('Scripts.StructTrain.TimeLearner.phasea_matrix')
        xml=blob(ROOT/'Bin',modules['dendritic']['Bin'],matrix.PARAMETERS,'dendritic_Bin')
        csv=blob(ROOT/'Bin',modules['dendritic']['Bin'],matrix.OBSERVATIONS,'dendritic_Bin')
        actual=matrix.extract(xml,csv,modules['dendritic']['Bin'])
        corpora={s:json.loads(blob(ROOT/'Bin',modules['axone']['Bin'],(BASE+f'P6/main-inputs-v1/span{s}_f20000.json')[4:],'axone_Bin'))
            for s in (25,50,100,200,480)}
        shared=[]
        for d,pattern in zip(sorted(actual['patterns'],key=lambda x:int(x['source_trial_id'])),corpora[480]['historical_matrix']):
            need(bits(d['pattern_isi'])==bits(pattern['isi_s']) and (d['label']=='target')==(pattern['role']=='target'),
                'phasea_current_dendritic_vs_axone_pattern_or_label_mismatch')
            shared.append(dict(dendritic_id=d['sample_id'],axone_id=pattern['id'],binary64_isi_s=bits(pattern['isi_s']),labels_equal=True))
        need(len(shared)==8,'phasea_complete_eight')
        prior=json.loads(blob(ROOT,ax,'Docs/StructTrain/AxoneTimeLearner/SharedPatternInputsAudit-20261130.json','axone_root'))
        unchanged=[]
        for row in prior['rows']:
            for side,files in row['historical_sources'].items():
                for ref in files:
                    raw=blob(ROOT/'Bin',modules['dendritic']['Bin'],ref['path'],'dendritic_Bin')
                    unchanged.append(dict(path=ref['path'],unchanged_from_original_shared_audit=len(raw)==ref['bytes'] and sha(raw)==ref['sha256']))
        need(len(unchanged)==20 and all(x['unchanged_from_original_shared_audit'] for x in unchanged),'historical_twenty_inputs_inventory_and_hashes')
        common=[]
        for name in ('NDatasetBase','NDatasetMatrix','NPulseGenerator','NPulseLTZone','NPulseMembrane','NPulseChannel'):
            for suffix in ('.cpp','.h'):
                path='Core/'+name+suffix
                pair={label:blob(ROOT/'Libraries/Nmsdk-PulseLib',heads['Libraries/Nmsdk-PulseLib'],path,label+'_PulseLib') for label,heads in modules.items()}
                common.append(dict(path=path,identical=pair['axone']==pair['dendritic'],sha256=sha(pair['axone'])))
        for name in ('PhaseAPatternMatrix.ru.md','PatternDurationCoverage-20261127.ru.md','PostPlanResearchBacklog.ru.md',
                     'CurrentStatus-20261201.ru.md','ColdModeMatrix-20261129.ru.md','ClassicNsGenFrozenCadence-20261130.ru.md'):
            blob(ROOT,den,'Docs/StructTrain/TimeLearner/'+name,'dendritic_root')
        for name in ('prepare_stopped_baseline.py','prepared_threshold.py','recognition_metrics.py','composite_source_evidence.py','stock_cold_characterization.py'):
            blob(ROOT,den,PY+name,'dendritic_root')
        for name in a.additional_dendritic_source:
            need(name.startswith(('Docs/StructTrain/TimeLearner/','Scripts/StructTrain/TimeLearner/','App/NeuroModelerConsole/'))
                 and '..' not in name.split('/') and '\\' not in name,'additional_source_workspace_path')
            blob(ROOT,den,name,'dendritic_root')
        result.update(analysis_complete=True,module_commits=modules,shared_480_historical_rows=shared,
            historical_twenty_input_files=unchanged,shared_component_sources=common,source_records=records,
            axone_corpora={str(s):dict(target_binary64=bits(v['target']['isi_s']),calibration_foils=len(v['calibration_foils']),
                new_test_foils=len(v['independent_test_foils']),historical_patterns=len(v['historical_matrix']),frequency_hz=v['frequency_hz']) for s,v in corpora.items()},
            existing_waveforms_can_be_rescored_but_not_resimulated_at_other_clocks=True,
            no_claim_of_matched_receiver_physics_or_calibration=True)
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','axone_root','dendritic_root','error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())

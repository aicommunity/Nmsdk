"""Compare five AX target/legacy matrices with pinned dendritic XML; no models."""
from __future__ import annotations
import argparse
import ast
from decimal import Decimal
import hashlib
import importlib.util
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


def git(*args,payload=None):
    p=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(ROOT/'Bin'),*args],input=payload,capture_output=True)
    if p.returncode:raise RuntimeError(p.stderr.decode('utf-8',errors='replace'))
    return p.stdout


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--generator',required=True,type=Path)
    p.add_argument('--main-corpus-root',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
    os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
                      GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    out=a.output.resolve();assert out.is_relative_to(CONTROL) and not out.exists();out.mkdir()
    result={'kind':'axone_shared_pattern_input_audit','schema_version':1,'input_vector_audit_complete':False,
        'models_executed':False,'analog_response_comparison_performed':False,
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        ast.parse(a.generator.read_bytes());spec=importlib.util.spec_from_file_location('shared_historical_pattern_parser',a.generator)
        parser=importlib.util.module_from_spec(spec);spec.loader.exec_module(parser)
        head=git('rev-parse','HEAD');refs=git('for-each-ref','--format=%(refname) %(objectname)')
        names=[f'Configs/SpikeSamples/StructTrain/{folder}/{side}/{filename}' for folder in parser.HISTORY.values()
               for side in ('Train','Test') for filename in ('Model_00.xml','Parameters_00.xml')]
        rows=git('ls-tree','-r',parser.BASE_BIN,'--',*names).decode().splitlines()
        assert len(rows)==20;oids=sorted({row.split()[2] for row in rows})
        git('-c','fetch.negotiationAlgorithm=noop','fetch','--quiet','--no-tags','--no-write-fetch-head',
            '--no-auto-maintenance','--recurse-submodules=no','--filter=blob:none','origin','--stdin',
            payload=('\n'.join(oids)+'\n').encode())
        inputs=parser.historical_p2(ROOT);summaries=[]
        def bits(values):return [struct.pack('>d',float(v)).hex() for v in values]
        for _,history in inputs:
            span=history['nominal_span_ms'];path=a.main_corpus_root/f'span{span}_f20000.json'
            raw=path.read_bytes();corpus=json.loads(raw);target=history['target']
            assert corpus['M']==4 and corpus['frequency_hz']==20000
            assert [Decimal(s) for s in corpus['target']['historical_isi_decimal_s']]==[Decimal(s) for s in target['historical_isi_decimal_s']]
            assert bits(corpus['target']['isi_s'])==bits(target['historical_isi_decimal_s'])
            previous=[r for r in history['trials'] if r['role'] in ('target','legacy_foil')]
            assert len(previous)==len(corpus['historical_matrix'])==8
            for original,current in zip(previous,corpus['historical_matrix']):
                assert original['id']==current['id'] and original['role']==current['role']
                assert bits(original['historical_isi_decimal_s'])==bits(current['isi_s'])
            summaries.append({'span_label_ms':span,'target_isi_decimal_s':target['historical_isi_decimal_s'],
                'target_isi_binary64_hex':bits(target['historical_isi_decimal_s']),
                'initial_pause_ms':str(Decimal(target['historical_isi_decimal_s'][0])*1000),
                'relative_pulse_times_ms':[str(Decimal(s)*1000) for s in target['relative_to_first_decimal_s']],
                'exact_nominal_span_ms':str(Decimal(target['relative_to_first_decimal_s'][-1])*1000),
                'target_binary64_equal':True,'historical_test_rows_equal':8,
                'expected_source_ticks_at_20khz':corpus['target']['expected_source_ticks'],
                'source_ticks_are_prior_declarations_not_new_measurements':True,
                'main_corpus_sha256':hashlib.sha256(raw).hexdigest(),'historical_sources':history['historical_sources']})
        assert len(summaries)==5 and git('rev-parse','HEAD')==head and git('for-each-ref','--format=%(refname) %(objectname)')==refs
        result.update(input_vector_audit_complete=True,historical_bin_commit=parser.BASE_BIN,spans_verified=5,
            source_xml_files_verified=20,legacy_matrices_verified=5,historical_test_rows_verified=40,rows=summaries,
            refs_and_head_unchanged=True,historical_parser_sha256=hashlib.sha256(a.generator.read_bytes()).hexdigest(),
            source_width_and_amplitude_reaudited_from_effective_dendritic_model=False)
    except Exception:result['failure']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},ensure_ascii=False))
    return 0 if result['input_vector_audit_complete'] else 1


if __name__=='__main__':raise SystemExit(main())

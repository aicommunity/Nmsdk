"""Generate declared P4/P6 input configurations only; never execute a model.

SplitMix64 and rejection sampling are defined here instead of relying on a
version-dependent library RNG. Expected ticks are declarations to be checked
against the actual ordinary generator before using any recognition outcome.
"""
from __future__ import annotations
import argparse
from decimal import Decimal, ROUND_CEILING
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
FREQUENCY=20000
MASK=(1<<64)-1

def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')

def digest(value):return hashlib.sha256(canonical(value)).hexdigest()

def frozen_write(path,value):
    raw=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')
    if path.exists() and path.read_bytes().replace(b'\r\n',b'\n')!=raw:
        raise FileExistsError('declare a new common-input corpus version')
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    return {'workspace_path':path.relative_to(ROOT).as_posix(),'canonical_lf_bytes':len(raw),
            'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()}

class SplitMix64:
    def __init__(self,seed):self.state=seed;self.draws=0
    def next(self):
        self.state=(self.state+0x9E3779B97F4A7C15)&MASK;z=self.state
        z=((z^(z>>30))*0xBF58476D1CE4E5B9)&MASK
        z=((z^(z>>27))*0x94D049BB133111EB)&MASK
        self.draws+=1;return z^(z>>31)
    def below(self,n):
        limit=(1<<64)-((1<<64)%n)
        while True:
            value=self.next()
            if value<limit:return value%n

def projected_ticks(isi):
    time=Decimal(0);ticks=[]
    for value in isi:
        time+=Decimal(value);ticks.append(int((time*FREQUENCY).to_integral_value(rounding=ROUND_CEILING)))
    return ticks

def historical(row):
    isi=row['historical_isi_decimal_s'];ticks=projected_ticks(isi)
    return {'id':row['id'],'role':row['role'],'isi_s':[float(v) for v in isi],
            'historical_isi_decimal_s':isi,'expected_source_ticks':ticks,
            'expected_relative_ticks':[t-ticks[0] for t in ticks]}

def sample_group(span,role,count,seed,first_isi,target_ticks,excluded,minimum):
    rng=SplitMix64(seed);duration=target_ticks[-1]-target_ticks[0]
    if duration<3*minimum:raise ValueError('common corpus interval constraint is infeasible')
    available=(duration-3*minimum+2)*(duration-3*minimum+1)//2
    if available<count+len(excluded):raise ValueError('insufficient unique candidate pairs')
    rows=[];attempts=0;rejections={'minimum_interval':0,'excluded_or_duplicate':0}
    while len(rows)<count:
        attempts+=1
        if attempts>1000000:raise ValueError('declared sampler attempt ceiling exceeded')
        inner=sorted((1+rng.below(duration-1),1+rng.below(duration-1)))
        relative=(0,*inner,duration)
        if any(b-a<minimum for a,b in zip(relative,relative[1:])):
            rejections['minimum_interval']+=1;continue
        ticks=tuple(target_ticks[0]+t for t in relative)
        if ticks in excluded:rejections['excluded_or_duplicate']+=1;continue
        excluded.add(ticks)
        isi=[float(first_isi),*((b-a)/FREQUENCY for a,b in zip(relative,relative[1:]))]
        rows.append({'id':f'span{span}_{role}_{len(rows):03d}','role':role,'isi_s':isi,
            'expected_source_ticks':list(ticks),'expected_relative_ticks':list(relative),
            'isi_json_sha256':digest(isi),'source_tick_json_sha256':digest(list(ticks))})
    return rows,{'seed_decimal':str(seed),'attempts':attempts,'rng_draws':rng.draws,'rejections':rejections}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--version',type=int,choices=(1,),default=1)
    args=p.parse_args();records=[]
    for span in (25,50,100,200,480):
        source=BASE/f'P2/historical-patterns/span{span}ms.json'
        raw=source.read_bytes().replace(b'\r\n',b'\n');legacy=json.loads(raw)
        previous=[historical(row) for row in legacy['trials'] if row['role'] in ('target','legacy_foil')]
        if len(previous)!=8:raise ValueError('historical matrix requires one target and seven foils')
        target=next(row for row in previous if row['role']=='target')
        calibration= json.loads((BASE/f'P2/manual-delay-calibrated-v1/span{span}_f20000.json').read_bytes())
        if target['expected_source_ticks']!=calibration['calibrated_source_ticks']:
            raise ValueError('historical tick projection differs from accepted native target')
        excluded={tuple(row['expected_source_ticks']) for row in previous}
        first=target['historical_isi_decimal_s'][0];minimum=40
        cal_seed=0x41584F4E00000000+span;test_seed=0x41584F4E10000000+span
        cal,cal_trace=sample_group(span,'calibration_foil',16,cal_seed,first,target['expected_source_ticks'],excluded,minimum)
        test,test_trace=sample_group(span,'test_foil',256,test_seed,first,target['expected_source_ticks'],excluded,minimum)
        value={'kind':'axone_common_input_corpus','schema_version':1,'corpus_id':f'P4-P6-common-span{span}-v{args.version}',
            'nominal_span_ms':span,'M':4,'frequency_hz':FREQUENCY,'source_class':'NPulseGeneratorTransit',
            'dataset_class':'NDatasetMatrix','pulse_width_s':.001,'amplitude':1.,'minimum_new_interval_ticks':minimum,
            'first_historical_isi_preserved':True,'same_actual_first_and_last_ticks_required':True,
            'historical_recipe':{'workspace_path':source.relative_to(ROOT).as_posix(),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()},
            'target':target,'historical_matrix':previous,'calibration_foils':cal,'independent_test_foils':test,
            'sampler':{'algorithm':'splitmix64-unbiased-pair-rejection-v1','two_uniform_internal_ticks_then_sort':True,
                'minimum_interval_applies_to_new_patterns_only':True,'exclude_physical_target_and_all_legacy_rows':True,
                'exclude_calibration_from_test':True,'exclude_duplicates':True,'exclude_close_but_distinct':False,
                'calibration':cal_trace,'test':test_trace,'maximum_attempts_per_group':1000000},
            'native_source_readback_required':True,'source_projection_is_measurement':False,'model_executed':False,
            'used_for_training_or_response_selection':False,'scientific_verdict':None}
        records.append(frozen_write(BASE/f'P6/common-inputs-v{args.version}/span{span}_f20000.json',value))
    manifest={'kind':'axone_common_input_corpus_manifest','schema_version':1,'corpus_version':args.version,
        'files':records,'spans_ms':[25,50,100,200,480],'calibration_foils_per_span':16,'test_foils_per_span':256,
        'generated_source_only':True,'model_executed':False,'native_readback_required':True,
        'generator_source_canonical_lf_sha256':hashlib.sha256(Path(__file__).read_bytes().replace(b'\r\n',b'\n')).hexdigest()}
    frozen_write(BASE/f'P6/common-inputs-v{args.version}/manifest.json',manifest)
    print(json.dumps({'input_files':5,'new_calibration_inputs':80,'new_test_inputs':1280,'models_executed':False}))

if __name__=='__main__':main()

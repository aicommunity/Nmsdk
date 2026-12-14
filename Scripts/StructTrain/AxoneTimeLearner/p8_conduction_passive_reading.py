"""Bounded full-stream reading for passive D1, without model execution.

Numerical equivalence and intermediate pulse-count changes are separate
results. A count-changing site is descriptive evidence, not a causal claim.
All actual events are retained; no ordinal matching or spike deletion.
"""
import csv
import hashlib
import itertools
import math
from pathlib import Path
import re
import struct

from Scripts.StructTrain.AxoneTimeLearner.framed_artifacts import FramedArtifactReader
from p8_scientific_dense_reading import Events

SAMPLES=30001


def need(condition,reason):
    if not condition:raise ValueError('p8_conduction_passive_'+reason)


def bits(value):
    need(math.isfinite(value),'finite_binary64_scalar')
    return struct.pack('>d',value)


def compare_scalars(original_root,original,current_root,current,header,*,perturb_current=None):
    """Exhaust both QCF streams; compare every decoded binary64 including -0.

    perturb_current is solely an explicit reader fault-control. It changes
    one in-memory parsed scalar by one ULP, never any primary file.
    """
    need(type(header) is list and 3<=len(header)<=390 and len(header)==len(set(header)) and
        header[:2]==['tick','time'],'declared_comparison_header')
    if perturb_current is not None:
        need(type(perturb_current) is tuple and len(perturb_current)==2 and
            all(type(v) is int for v in perturb_current) and 0<=perturb_current[0]<SAMPLES and
            2<=perturb_current[1]<len(header),'single_explicit_fault_coordinate')
    readers=[FramedArtifactReader(Path(root)/record['path'],record)
        for root,record in ((original_root,original),(current_root,current))]
    streams=[csv.reader(reader.lines()) for reader in readers]
    need(all(next(stream,None)==header for stream in streams),'exact_both_headers')
    digests=[hashlib.sha256(),hashlib.sha256()];mismatches=0;first=[];rows=0;perturbed=0
    for pair in itertools.zip_longest(*streams):
        need(rows<SAMPLES and all(cells is not None and len(cells)==len(header) for cells in pair),'both_complete_row_shapes')
        values=[[float(cell) for cell in cells] for cells in pair]
        need(all(all(math.isfinite(value) for value in row) and row[0]==rows for row in values),'finite_ordered_comparison_rows')
        if perturb_current is not None and rows==perturb_current[0]:
            column=perturb_current[1];values[1][column]=math.nextafter(values[1][column],math.inf);perturbed+=1
        for column,(before,after) in enumerate(zip(*values)):
            a,b=bits(before),bits(after);digests[0].update(a);digests[1].update(b)
            if a!=b:
                mismatches+=1
                if len(first)<32:first.append(dict(tick=rows,column=header[column],original_binary64=a.hex(),current_binary64=b.hex()))
        rows+=1
    need(rows==SAMPLES and perturbed==(1 if perturb_current is not None else 0),'all_rows_and_exact_fault_scope')
    return dict(complete=True,rows=rows,scalars=rows*len(header),differing_scalars=mismatches,first_differences=first,
        original_binary64_sha256=digests[0].hexdigest(),current_binary64_sha256=digests[1].hexdigest(),
        framed_verifications=[reader.verification() for reader in readers],epsilon_used=False,
        explicit_reader_fault_injected=perturb_current is not None,primary_files_modified=False)


def roster(declaration):
    need(declaration['observer_links_created'] is False and declaration['values_are_post_calculation_reads'] is True and
        declaration['potential_units']=='arbitrary_model_units','passive_declaration')
    sections=declaration['topology']['sections'];sites=declaration['sites']
    need(type(sections) is list and 1<=len(sections)<=16 and type(sites) is list and 1<=len(sites)<=128,'bounded_declared_roster')
    expected=[]
    for section in sections:
        name=section['id'];count=section['segments'];carrier=section['carrier']
        need(type(name) is str and re.fullmatch('[A-Za-z0-9_]+',name) and type(count) is int and 1<=count<=16 and
            carrier in ('NAxoneChain','NAxoneChainAndDelay'),'section_identity_and_carrier')
        for n in range(1,count+1):
            expected.append((name+'.Segment'+str(n),True))
            if carrier=='NAxoneChainAndDelay' and n<count:expected.append((name+'.Delay'+str(n),False))
    need(len(expected)==len(sites) and len({path for path,_ in expected})==len(expected),'all_unique_existing_sites')
    for site,(path,membrane) in zip(sites,expected):
        need(set(site)=={'path','class_name','membrane_recorded'} and site['path']==path and
            site['membrane_recorded'] is membrane and type(site['class_name']) is str and site['class_name'],
            'ordered_existing_site_declaration')
    return expected


def read_intermediate(root,reference,declaration,common_reference):
    sites=roster(declaration)
    need(reference['samples']==SAMPLES and reference['dense']['raw_bytes']<=64*1024**2,'complete_bounded_intermediate_reference')
    header=['tick','time','source'];columns=[]
    for path,membrane in sites:
        column=len(header);header.extend([path+'_input',path+'_output'])
        soma=len(header) if membrane else None
        if membrane:header.append(path+'_soma_sum_potential')
        columns.append((column,soma))
    reader=FramedArtifactReader(Path(root)/reference['dense']['path'],reference['dense'])
    anchor=FramedArtifactReader(Path(root)/common_reference['path'],common_reference)
    stream=csv.reader(reader.lines());common=csv.reader(anchor.lines())
    need(next(stream,None)==header,'exact_complete_intermediate_header')
    anchor_header=next(common,None)
    need(type(anchor_header) is list and len(anchor_header)==15 and anchor_header[:3]==['tick','time','source'],'common_trace_anchor_header')
    source=Events();events=[(Events(),Events()) for _ in sites]
    ranges=[dict(minimum=math.inf,maximum=-math.inf) if soma is not None else None for _,soma in columns]
    rows=0;scalars=0
    for cells,baseline in itertools.zip_longest(stream,common):
        need(rows<SAMPLES and cells is not None and baseline is not None and len(cells)==len(header) and
            len(baseline)==15,'complete_intermediate_and_anchor_rows')
        values=[float(value) for value in cells];anchor_values=[float(value) for value in baseline]
        need(all(math.isfinite(v) for v in values+anchor_values) and values[0]==rows and values[2] in (0.,1.) and
            all(bits(a)==bits(b) for a,b in zip(values[:3],anchor_values[:3])),'exact_tick_time_source_against_common_trace')
        source.observe(rows,values[2])
        for n,(column,soma) in enumerate(columns):
            events[n][0].observe(rows,values[column]);events[n][1].observe(rows,values[column+1])
            if soma is not None:
                ranges[n]['minimum']=min(ranges[n]['minimum'],values[soma]);ranges[n]['maximum']=max(ranges[n]['maximum'],values[soma])
        rows+=1;scalars+=len(values)
    need(rows==SAMPLES,'all_intermediate_ticks_read')
    result=[]
    for n,(path,membrane) in enumerate(sites):
        incoming,outgoing=[item.finish(rows) for item in events[n]]
        result.append(dict(path=path,membrane_recorded=membrane,input_events=incoming,output_events=outgoing,
            input_pulse_count=len(incoming),output_pulse_count=len(outgoing),pulse_count_changed=len(incoming)!=len(outgoing),
            any_right_censored=any(event['right_censored'] for event in incoming+outgoing),soma_sum_potential_range=ranges[n]))
    return dict(complete=True,samples=rows,scalars=scalars,source_events=source.finish(rows),sites=result,
        count_changing_sites=[row['path'] for row in result if row['pulse_count_changed']],
        framed_verification=reader.verification(),anchor_verification=anchor.verification(),all_declared_sites_read=True,
        pulse_definition='contiguous_samples_strictly_above_0.5_model_units',events_discarded=False,
        causal_localization_attested=False,models_executed=False,potential_units='arbitrary_model_units')

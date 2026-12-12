"""Read verified compact analysis reports. No raw recording access or model calls."""
import hashlib
import json
import math
import sys
from pathlib import Path


def load_result(primary, replica, attempt):
    job = {'a1':'short20k-all-reference-analysis-20261212-a1', 'a2':'short20k-reference-pdf-20261212-a1'}[attempt]
    name = Path('runs')/job/'result.json.archive.json'
    reference = json.loads((primary/name).read_bytes())
    assert reference == json.loads((replica/name).read_bytes())
    assert reference['study_id']=='dendr-timelearner2' and reference['archive_id']=='5cbbc5fc-e234-404b-939b-62ee332464f2'
    sha = reference['sha256']
    assert reference['object']==f'objects/sha256/{sha[:2]}/{sha}' and reference['bytes']<2*1024**2
    for root in (primary,replica):
        content = (root/reference['object']).read_bytes()
        assert len(content)==reference['bytes'] and hashlib.sha256(content).hexdigest()==sha
    report = json.loads(content)
    assert report['execution']=='completed' and report['validity']=='valid'
    assert report['Native_calls']==report['new_scientific_windows']==0 and not report['criterion_changed']
    cases = {v['case_id']:v for v in report['cases']}
    assert len(cases)==len(report['cases'])==24
    return cases,reference


def summarize(roots, receipts):
    old,a = load_result(*roots,'a1')
    now,b = load_result(*roots,'a2')
    assert set(now)==set(old)=={r['case_id'] for r in receipts}
    rows = []
    for r in receipts:
        key = r['case_id']
        v,u = now[key], old[key]
        for field in ('source_result','configuration','reference_complete','all_reference_groups',
                      'first_group_geometry','single_evidence'):
            assert v[field]==u[field], (key,field)
        assert v['source_result']['sha256']==r['sources'][r['controller']+'/cases/'+key+'/result.json']
        assert v['four_single_positions_and_complete_windows_checked']
        assert v['six_omission_traces_and_geometry_independently_recomputed']
        assert v['reference_complete']==r['four_references']
        model = v['configuration']['model']
        assert model['frequency_hz']==20000 and model['branch']==(r['topology']=='branch')
        assert model['normalization']=={'rs':'N1','ns':'N0'}[r['norm']]
        assert len(v['curve_sha256'])==10 and len(v['peaks'])==len(u['peaks'])==5
        for p,q in zip(v['peaks'],u['peaks']):
            assert p['role']==q['role'].encode('cp1251').decode('utf8')
            assert all(p[k]==q[k] for k in ('samples','maximum','peak_elapsed_ms'))
            assert p['samples']==30001
        groups = v['all_reference_groups']
        assert [x['selection']['geometry']['validity'] for x in groups]==r['stages']
        assert groups[0]['selection']==v['first_group_geometry']
        geometry = groups[0]['selection']['geometry']
        single = v['single_evidence']
        events = [1000*x['event_elapsed_seconds'] for x in single]
        assert [x['source_ordinal'] for x in single]==list(range(4))
        assert all(x['model_unchanged'] and x['sample_count']==30001 and x['original_event_position_checked']
                   for x in single)
        assert math.isclose(events[3]-events[0],r['duration_ms'],abs_tol=1e-8)
        offset = 1000*groups[0]['selection']['actual_assigned_onset']-events[0]
        assert math.isclose(offset,0.05,abs_tol=1e-8)
        maxima = []
        for candidate in geometry['candidates']:
            peak = candidate['maximum']
            elapsed = 1000*peak['time']-offset
            assert math.isclose(elapsed,peak['first_sample']*.05,abs_tol=1e-7)
            maxima.append(dict(time_ms=elapsed,amplitude=peak['amplitude'],status=candidate['status'],
                               necessary_inputs=[i+1 for i in candidate['necessary_inputs']],
                               controls=candidate['controls']))
        assert v['omission_maxima'][0]['maximum']==v['peaks'][0]['maximum']
        rows.append(dict(case_id=key, capacitance_pf=r['capacitance_pf'],duration_ms=r['duration_ms'],
                         topology=r['topology'],normalization=r['norm'],events_ms=events,
                         first_interval_ms=events[1]-events[0],first_single_peak_ms=single[0]['peak_elapsed_ms'],
                         first_single_delay_ms=single[0]['peak_elapsed_ms']-events[0],
                         first_single_maximum=single[0]['maximum'],time_origin_shift_ms=offset,
                         first_group_candidates=maxima,selected_index_zero_based=geometry['selected_candidate'],
                         full_and_omissions_and_repeat=v['omission_maxima'],stages=r['stages'],
                         trace_hashes=v['curve_sha256']))
    comparisons = []
    for cap,span in sorted({(x['capacitance_pf'],x['duration_ms']) for x in rows}):
        matched = [x for x in rows if (x['capacitance_pf'],x['duration_ms'])==(cap,span)]
        assert len(matched)==4
        comparisons.append(dict(capacitance_pf=cap,duration_ms=span,first_interval_ms=matched[0]['first_interval_ms'],
                    first_single_delay_ms=matched[0]['first_single_delay_ms'],
                    first_group_geometry_equal=all(x['first_group_candidates']==matched[0]['first_group_candidates']
                                                 for x in matched),
                    unique_sets_of_ten_first_channel_curves=len({tuple(x['trace_hashes']) for x in matched}),
                    same_events=all(x['events_ms']==matched[0]['events_ms'] for x in matched),
                    all_four_references=sum(len(x['stages'])==4 and set(x['stages'])=={'valid'} for x in matched)))
    return dict(sources=[a,b],cases=rows,comparison=comparisons,labels_repaired=True,
                numerical_agreement_across_editions=True,first_channel_only=True,
                trace_hash_order='full, single 1-4, omission 1-4, full repeat',new_model_windows=0)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    receipt = json.loads(Path(sys.argv[3]).read_bytes())
    report = summarize([Path(p) for p in sys.argv[1:3]], receipt['cases'])
    with Path(sys.argv[4]).open('x',encoding='utf8') as stream:
        json.dump(report,stream,indent=2,allow_nan=False)
    print(json.dumps(report['comparison'],indent=2))

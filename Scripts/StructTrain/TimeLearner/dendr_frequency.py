"""Physical equivalence of the two independently measured source programs.

At 2000 Hz the preserved historical decimal program can quantize to a coarse
event grid. At 20000 Hz the admitted program deliberately reproduces that grid.
Their literal ISI lists and pattern hashes therefore need not be identical.
"""
from .native_evidence import require


def require_same_physical_corpus(left,right):
    require(left['kind']==right['kind']=='dendr_timelearner2_measured_common_corpus' and
        left['M']==right['M']==4 and left['nominal_span_ms']==right['nominal_span_ms'] and
        {left['frequency_hz'],right['frequency_hz']}=={2000,20000} and
        len(left['patterns'])==len(right['patterns'])==280,'dendr_frequency_corpus_scope')
    lf,rf=left['frequency_hz'],right['frequency_hz']
    for a,b in zip(left['patterns'],right['patterns']):
        require(all(a[k]==b[k] for k in ('id','role','group')),'dendr_frequency_pattern_identity')
        for field in ('expected_source_ticks','expected_rising_edge_ticks','expected_pulse_high_sample_counts'):
            # Adjacent historical pulses can form one uninterrupted high
            # interval. Keep four source events while comparing the actual,
            # possibly smaller rising-edge/width inventories unchanged.
            require(len(a[field])==len(b[field]) and 1<=len(a[field])<=4 and
                (field!='expected_source_ticks' or len(a[field])==4) and
                all(x*rf==y*lf for x,y in zip(a[field],b[field])),
                'dendr_frequency_measured_pulse_changed:'+field)
    return dict(kind='dendr_timelearner2_measured_frequency_equivalence',schema_version=1,
        patterns=280,source_onsets_rising_edges_and_pulse_widths_equal=True,
        literal_program_identity_required=False,independent_source_admission_still_required=True)

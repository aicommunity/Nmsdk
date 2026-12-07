"""Explain declared and effective Rs bounds from retained physical witnesses.

This diagnostic preserves the original training outcome. A local bound or
residual is not a fresh certificate and does not prove physical infeasibility.
"""
import argparse
import json
from pathlib import Path

from .domain_evidence import audit_resistance_domain, _property
from .native_evidence import load, number, require


def describe_resistance_search(summary):
    history=summary['historical_summary'];search=history['runtime_plan']['search']
    require(search['normalization']=='N1' and search.get('capacitance_search')is None,
        'resistance_diagnostic_requires_fixed_capacitance_Rs_search')
    bounds=search['bounds'];domains=[]
    for index,record in enumerate(history['resistance_domains']):
        audited=audit_resistance_domain(record)
        row=dict(index=index,input_index=record['input_index'],status=record['status'],
            reason=record['reason'],geometry=record['geometry'],audit=audited,
            base_model_revision=record['base_model_revision'],preview_model_revision=record['preview_model_revision'])
        if audited['physics_verified']:
            bound=bounds[record['input_index']]
            low=max(number(bound['minimum_resistance']),audited['minimum_resistance'])
            high=min(number(bound['maximum_resistance']),audited['maximum_resistance'])
            require(low<=high,'resistance_diagnostic_empty_declared_intersection')
            nodes={node['path']:node for node in record['preview_model']['nodes']};channels=[]
            for c in record['channels']:
                node=nodes['$.'+c['path']]
                channels.append(dict(c,capacity_F=_property(node,'Capacity'),frequency_hz=int(node['frequency_hz']),
                    resistance_ohms={key:_property(node,key)for key in ('Resistance','RestingResistance','FBResistance')}))
            row.update(declared_minimum_resistance=bound['minimum_resistance'],declared_maximum_resistance=bound['maximum_resistance'],
                effective_minimum_resistance=low,effective_maximum_resistance=high,channels=channels,
                policy=record['policy'],source_amplitude=record['source_amplitude'])
        domains.append(row)
    selected=[]
    for candidate in history['candidates']:
        if candidate['measurement_purpose']!='selected_state_restore':continue
        i=candidate['input_index'];parameters=candidate['full_parameters'];matches=[]
        for d in domains:
            if d['input_index']!=i or not d['audit']['physics_verified'] or len(d['geometry'])!=len(parameters):continue
            geometry=[dict(p)for p in parameters];geometry[i]['resistance']=d['geometry'][i]['resistance']
            if geometry==d['geometry']:matches.append(d)
        intervals=sorted({(d['effective_minimum_resistance'],d['effective_maximum_resistance'])for d in matches})
        row={key:candidate[key]for key in ['input_index','model_revision','model_epoch','parameters',
            'amplitude_residual','timing_low','timing_high','within_amplitude','within_timing']}
        row.update(geometry_matching_domain_indices=[d['index']for d in matches],
            geometry_matching_effective_intervals=intervals,
            association_scope='same full input geometry and unchanged declared capacitance profile; not a fresh final certificate',
            at_effective_minimum=None,at_declared_minimum=candidate['parameters']['resistance']==bounds[i]['minimum_resistance'])
        if len(intervals)==1:
            row['at_effective_minimum']=candidate['parameters']['resistance']==intervals[0][0]
        selected.append(row)
    return dict(kind='timelearner_retained_resistance_search_domain_diagnostic',schema_version=1,
        source_training_outcome=summary['outcome'],source_reason=summary['reason'],
        mathematical_training_outcome_unchanged=True,domains=domains,selected_local_restores=selected,
        fresh_final_verification_performed=False,physical_infeasibility_proved=False,
        new_Train=False,new_Native_calls=0,scientific_verdict=None)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('summary',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args(argv);result=describe_resistance_search(load(args.summary))
    from .generated_metadata import write_json_record
    write_json_record(args.output,result,output_root=args.output.parent)


if __name__=='__main__':main()

"""Read genuine cold-construction output, without claiming physical conduction.

Native assertions inspect the live graph. This reader independently checks the
saved bindings/roster/identity symmetry; no waveform or training is inferred.
"""
import copy
import math
import re


def need(condition,reason):
    if not condition:raise ValueError('P8_symmetric_reading_'+reason)


def signature(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}',value) is not None


def audit(study,source):
    need(type(study) is dict and study.get('kind')=='axone_p8_symmetric_M4_construction' and
        study.get('schema_version')==1 and study.get('complete') is True and
        study.get('scientific_P8_complete') is False and study.get('physical_calculations')==0,'study_scope')
    reports=study.get('reports');recipes=source.get('cases')
    need(type(reports) is list and type(recipes) is list and len(reports)==len(recipes)==5,'five_sizes')
    observed=[]
    for count,row,recipe in zip((1,2,4,8,16),reports,recipes):
        need(row['receiver_count']==recipe['receiver_count']==count and row['physical_calculations']==0 and
            row['common_stem_nodes']==1 and row['private_nodes_per_path']==3 and row['paths_per_receiver']==4,'cold_M4_recipe')
        bindings=row['bindings'];receivers=bindings['receivers'];fingerprints=row['fingerprints'];identities=fingerprints['recipients']
        expected=[r['receiver_id'] for r in recipe['receiver_targets']]
        need(len(receivers)==len(identities)==len(expected)==count and
            [r['id'] for r in receivers]==[r['receiver_id'] for r in identities]==expected and len(set(expected))==count,'ordered_all_receiver_roster')
        need(all(signature(fingerprints[k]) for k in ('tree_sha256','source_model_sha256','bindings_sha256')),'component_fingerprints')
        hashes=[];thresholds=[];ports=[];names=[]
        for receiver,identity in zip(receivers,identities):
            need(signature(identity['model_sha256']) and type(identity['threshold']) in (int,float) and math.isfinite(identity['threshold']),'receiver_identity')
            hashes.append(identity['model_sha256']);thresholds.append(identity['threshold']);names.append(receiver['receiver'])
            paths=receiver['paths'];need(type(paths) is list and len(paths)==4,'all_four_paths')
            need(len({p['id'] for p in paths})==len({p['membrane'] for p in paths})==len({p['soma'] for p in paths})==4,'distinct_banks')
            for path in paths:
                need(type(path['port']) is str and path['port'] and path['source_endpoint'] in ('section_output','tree_output'),'declared_terminal_endpoint');ports.append(path['port'])
        need(len(set(ports))==4*count and len(set(names))==count,'private_receiver_leaves')
        need(len(set(hashes))==len(set(thresholds))==1,'identical_cold_receiver_physics')
        observed.append(dict(receiver_count=count,all_receivers_read=count,private_ports_read=len(ports),cold_symmetric=True,physical_calculations=0))
    return dict(complete=True,sizes=observed,receivers_read=31,private_ports_read=124,
        native_live_graph_assertions_required=True,waveforms_observed=False,training_observed=False,scientific_P8_complete=False)


def actual_output_fault_controls(study,source):
    """Six corruptions of retained actual output; no synthetic positive output."""
    controls=[]
    for name in ('missing_size','missing_receiver','duplicate_private_port','changed_receiver_physics','fake_calculation','wrong_receiver_order'):
        value=copy.deepcopy(study)
        if name=='missing_size':value['reports'].pop()
        elif name=='missing_receiver':value['reports'][1]['bindings']['receivers'].pop()
        elif name=='duplicate_private_port':
            rows=value['reports'][1]['bindings']['receivers'];rows[1]['paths'][0]['port']=rows[0]['paths'][0]['port']
        elif name=='changed_receiver_physics':
            row=value['reports'][1]['fingerprints']['recipients'][1];row['model_sha256']='0'*64 if row['model_sha256']!='0'*64 else '1'*64
        elif name=='fake_calculation':value['reports'][0]['physical_calculations']=1
        else:value['reports'][1]['bindings']['receivers'].reverse()
        try:audit(value,source)
        except (ValueError,KeyError,TypeError,IndexError):controls.append(name)
        else:raise ValueError('P8_symmetric_reading_fault_accepted_'+name)
    return controls

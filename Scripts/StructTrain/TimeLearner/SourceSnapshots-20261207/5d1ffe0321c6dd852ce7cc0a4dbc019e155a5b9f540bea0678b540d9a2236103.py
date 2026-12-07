import json, os
base='/media/user/Data/NmsdkStructTrainArchive/TimeLearnerAudit-20261014-rsfloor/runs/a48e2bd-br480-rmin10-20261014'
d=json.load(open(base+'/diagnostics/dynamics_summary.json'))
chs=d['channels']
outs=[v['output'] for v in chs.values() if v.get('output') and v['output'].get('min') is not None and v['output'].get('max') is not None]
gains=[v['explicit_step_gain_from_observed_time_constant'] for v in chs.values() if v.get('explicit_step_gain_from_observed_time_constant') and v['explicit_step_gain_from_observed_time_constant'].get('max') is not None]
mems=list(d['membrane_sum_potentials'].values())
syns=list(d['synapse_resistances'].values())
print('channels',len(chs),'output_min',min(x['min'] for x in outs),'output_max',max(x['max'] for x in outs),'channel_sign_crossings',sum(v['samples_crossing_expected_sign'] for v in chs.values()),'signed_envelope_violations',sum(v['samples_outside_expected_signed_envelope'] for v in chs.values()),'absolute_bound_violations',sum(v['samples_outside_absolute_rest_bound'] for v in chs.values()),'null_declared_type',sum(v.get('declared_channel_type') is None for v in chs.values()),'step_gain_max',max(x['max'] for x in gains),'step_gain_over_1',sum(v['samples_step_gain_over_1'] for v in chs.values()),'step_gain_over_2',sum(v['samples_step_gain_over_2'] for v in chs.values()),'invalid_gain_estimates',sum(v['invalid_step_gain_estimates'] for v in chs.values()))
print('membrane_components',len(mems),'membrane_sum_global_min',min(x['min'] for x in mems),'membrane_sum_global_max',max(x['max'] for x in mems))
print('soma',d['soma_sum_potential'])
print('synapse_stats',len(syns),'resistance_min_global',min(x['min'] for x in syns if x.get('min') is not None),'resistance_max_global',max(x['max'] for x in syns if x.get('max') is not None))
print('nonfinite_examples',len(d['non_finite_examples']))
print('files:')
for root,dirs,files in os.walk(base):
    for name in files:
        p=os.path.join(root,name)
        print(os.path.getsize(p),p)

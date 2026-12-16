"""Direct design for the 25 pF shared branch from one target.

The recipe holds the untrained hardware specification and kernel only.
Previous target intervals, observation windows and run name are removed.
No calibration or evaluation packets are arguments of the fitting step.
"""
from copy import deepcopy
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from struct import pack

from . import common_dendritic_window as window
from . import common_temporal_comparison as common
from . import dendr_cold_design as design
from . import dendr_region_design as region
from . import dendr_single_contact as single_contact
from .model_identity import canonical_model_sha256 as digest
from .native_evidence import load, require
from .native_pipeline_worker import audit_execution, validate_job


# Complete target-free D2 declaration, including the original untrained archive.
RECIPE = 'e796144c2c9099def3066741f9086701857aeb78b95ef09d2a145e265cb126b7'


def recipe(original):
    """Return a detached specification, refusing edits outside the three removed fields."""
    data = deepcopy(original)
    signature = data.pop('sha256')
    require(digest(data) == signature, 'fit_template_digest')
    cfg = data['configuration']
    del cfg['run_id'], cfg['windows'], cfg['model']['initial_isi']
    require(digest(data) == RECIPE, 'fit_unverified_recipe')
    return data


def initial_job(spec, target, run):
    """The target supplies both the source and all four reference windows."""
    require(digest(spec) == RECIPE, 'fit_unverified_recipe')
    require(type(run) is str and run.strip(), 'fit_run')
    p = window.decode(target)
    job = deepcopy(spec)
    c = job['configuration']
    c['run_id'] = run
    c['model']['initial_isi'] = list(p.isi)
    c['windows'] = [dict(begin=max(0., t/common.HZ-.001), end=t/common.HZ+.06)
                    for t in p.ticks]
    job['sha256'] = digest(job)
    validate_job('preflight', job)
    return job


def _snapshot_job(job, proposal):
    """Materialize one design as physical DATA, never as native search convergence.

    The native group reservation cannot fit in one byte. As in D15, the
    resulting cold stop must be audited for zero probes and sampled frames.
    """
    require(proposal['status'] == 'check' and proposal['proposals'] == 1
            and not proposal['test_used'] and not proposal['calibrated']
            and not proposal['training_certificate'] and proposal['new_trials'] == 0,
            'fit_no_proposal')
    fixed = deepcopy(job)
    del fixed['sha256']
    c = fixed['configuration']
    c['run_id'] += '/fixed'
    c['composite_measurement']['maximum_total_primary_bytes'] = 1
    inputs = []
    for p in proposal['parameters']:
        require(type(p['length']) is int and type(p['synapses']) is int and
                p['resistance'] == int(p['resistance']), 'fit_discrete_parameters')
        inputs.append(dict(attachment=p['length'], resistance=int(p['resistance']),
                           synapses=p['synapses']))
    model = c['model']
    r = proposal['resistance']
    bound = c['search']['bounds'][2]
    require(len(inputs) == 4 and inputs[0] == inputs[1]
            and inputs[0]['attachment'] == proposal['placement']['new_length']
            and inputs[0]['attachment'] > inputs[2]['attachment'] > 1
            and inputs[2]['attachment'] == proposal['middle']
            and inputs[2]['resistance'] == r and inputs[2]['synapses'] == proposal['count']
            and inputs[3] == model['inputs'][3]
            and model['configured_minimum_resistance'] <= r <= bound['maximum_resistance'],
            'fit_invalid_geometry')
    bound.update(minimum_resistance=r, maximum_resistance=r)
    model.update(inputs=inputs, allocated_cable_lengths=[inputs[0]['attachment']])
    fixed['sha256'] = digest(fixed)
    validate_job('train', fixed)
    return fixed


def fit(spec, target, run, preflight, *, correct_timing=False):
    """Return the deterministic prediction and at most one fixed geometry.

    Invalid inputs and unresolvable peaks fail closed. No alternate geometry,
    tolerance, threshold or nearest example is tried.
    """
    job = initial_job(spec, target, run)
    audit_execution('preflight', Path(preflight), job)
    initial = load(Path(preflight)/'initial-state.json')
    proposal, y = design.propose(initial, window.drive(target), min_resistance=8600000,
                                 max_length=512, max_contacts=128, tolerance=1.e-5,
                                 correct_timing=correct_timing)
    if proposal['status'] != 'check':
        return proposal, y, None
    require(len(y) == common.END+1 and all(isfinite(a) and 0 <= a < 1. for a in y),
            'fit_reference_threshold')
    require(abs(proposal['third']['offset']) <= 2 and
            abs(proposal['third']['amplitude_error']) <= 1.e-5 and proposal['gap'] > 4.e-10,
            'fit_proposal_bounds')
    return proposal, y, _snapshot_job(job, proposal)


def audit_snapshot(job, preflight, directory, conversion):
    """Check a native assembly stop. A single control tick is not a training trial."""
    from .physical_model_data_evidence import audit_physical_model_data
    directory = Path(directory)
    validate_job('train', job)
    start = audit_execution('preflight', Path(preflight), job)
    result = audit_execution('train', directory, job)
    execution = load(directory/'execution.json')
    stopped = load(directory/'train_stopped_state.json')
    data = load(directory/'train_physical_model_data.json')
    audit_physical_model_data(data)
    # audit_execution checks recorded evidence, not the live process. Bind the
    # diagnostic stop separately to the native round-trip and closure records.
    conversion = Path(conversion)
    converted = load(conversion/'model.json')
    export = load(conversion/'execution.json')
    audit_physical_model_data(converted, frozen=True)
    require(export['sha256'] == digest({k:v for k,v in export.items() if k != 'sha256'})
            and export['execution'] == 'completed' and export['physical_roundtrip_verified'] is True
            and export['model_ticks'] == 0 and not export['training_certificate_transferred']
            and not export['calibration_confirmed'] and not export['controller_checkpoint_created']
            and export['model_sha256'] == converted['sha256']
            and export['source_model_data_sha256'] == data['sha256']
            and converted['source_model_data'] == data
            and converted['model_revision'] == data['model_revision'], 'fit_snapshot_roundtrip')
    folders = [Path(preflight), directory, conversion]
    require(all(load(p.parent/'closed.json')['rc'] == 0 for p in folders)
            and len({load(p.parent/'start.json')['exe'] for p in folders}) == 1,
            'fit_snapshot_run')
    require(job['configuration']['composite_measurement']['maximum_total_primary_bytes'] == 1
            and result['completed_boundary'] is False and execution['execution'] == 'completed'
            and result['training_audit']['package_digest_verified'] is True
            and result['training_audit']['terminal_events'] == 0
            and result['training_outcome'] == stopped['training_outcome'] == 'budget_exhausted'
            and stopped['reason'] == 'native_composite_primary_byte_budget_exhausted'
            and stopped['state_kind'] == data['source_boundary']['state_kind'] == 'diagnostic'
            and execution['model_ticks'] == 1
            and execution['native_execution_counts'] == {'native_trials': 0, 'sampled_frames': 0}
            and data['configuration'] == job['configuration']
            and data['parameters'] == stopped['trained_inputs']
            and data['model_revision'] == stopped['model_revision'] == start['model_revision']
            and data['certificate'] is None, 'fit_unverified_snapshot')
    return data


@dataclass(frozen=True)
class RegionPlan:
    """One target, one preflight, one geometry. The proposed threshold is diagnostic."""
    job_sha256: str
    ticks: tuple
    decision: (region.Decision | region.ExtendedDecision | region.TipDecision |
               region.SharedDecision | single_contact.SingleContact)

    @property
    def layout(self):
        if isinstance(self.decision, region.TipDecision):
            return self.decision.nominal
        return self.decision

    @property
    def first_site(self):
        if isinstance(self.layout, region.ExtendedDecision):
            tip = self.layout.tip
            require(type(tip) is int and self.layout.selected.length < tip <= 512,
                    'region_extension_bounds')
            return tip
        return self.layout.selected.length

    def request(self):
        """Exact fields accepted by BranchDistalRegionAtTwentyKHz."""
        m = self.layout.selected
        row = dict(ticks=list(self.ticks), site=m.site, length=m.length,
                   resistance=m.resistance, middle_scale=1. + m.middle,
                   distal_scale=1. + m.distal, threshold=self.decision.threshold)
        if isinstance(self.decision, single_contact.SingleContact):
            require(m.length == self.decision.initial.length, 'region_single_length')
            region._validate_layout(m, self.decision.initial)
            row['middle_contacts'] = 1
        if isinstance(self.layout, region.ExtendedDecision):
            row['tip'] = self.first_site
        if isinstance(self.decision, region.TipDecision):
            res = self.decision.tip_resistance
            require(type(res) is int and 8600000 <= res <= 86000000,
                    'region_tip_resistance')
            require(self.decision.probe == region._prefix_probe(self.ticks)
                    and 0. <= self.decision.probe_peak < self.decision.threshold - 4.e-10,
                    'region_tip_probe')
            row['tip_resistance'] = res
        elif isinstance(self.decision, region.SharedDecision):
            res = self.decision.shared_resistance
            require(type(res) is int and 8600000 <= res <= 86000000,
                    'region_shared_resistance')
            require(self.decision.probe == region._prefix_probe(self.ticks)
                    and 0. <= self.decision.probe_peak < self.decision.threshold - 4.e-10,
                    'region_shared_probe')
            original = self.decision.base.selected
            require((m.site, m.length, m.resistance, m.middle) ==
                    (original.site, original.length, original.resistance, original.middle)
                    and 1 < m.site < m.length <= 512 and abs(m.distal) <= .04,
                    'region_shared_layout')
            row['shared_resistance'] = res
        return row


def _automatic_region(initial, ticks, map_tasks):
    """Choose one bank from the initial trace, with no retry on a failed fit."""
    return _automatic_prepared(initial, ticks, region._prepare(initial, ticks), map_tasks)


def _automatic_prepared(initial, ticks, prepared, map_tasks):
    packets, design, _ = prepared
    if design['status'] != 'check':
        raise ValueError(design.get('reason') or 'initial design not admitted')
    count = design.get('count')
    if type(count) is not int or count not in (1, 2):
        raise ValueError("unsupported middle contact count")
    if count == 1:
        return single_contact._fit_single(initial, ticks, prepared, map_tasks=map_tasks,
                                          automatic=True)
    probe = region._prefix_probe(ticks)
    base = region._fit_pair(initial, ticks, prepared, map_tasks=map_tasks,
                            refine=True, resolve_conflict=True)
    return region._fit_shared(ticks, packets, probe, base, map_tasks=map_tasks)


def fit_region(spec, target, run, preflight, *, map_tasks=map, extended=False, guarded=False,
               shared=False, single=False, automatic=False):
    """Use only the released target and the audited, untrained one-section model.

    With automatic=True the initial calculation selects one middle contact or
    a pair with a shared distal contact. An insufficient delay range may
    move a single contact one section outwards. Other modes remain explicit.
    """
    job = initial_job(spec, target, run)
    audit_execution('preflight', Path(preflight), job)
    initial = load(Path(preflight)/'initial-state.json')
    ticks = window.decode(target).ticks
    require(type(extended) is bool, 'region_extension_mode')
    require(type(guarded) is bool and (not guarded or extended), 'region_guard_mode')
    require(type(shared) is bool and not (extended and shared), 'region_shared_mode')
    require(type(single) is bool and not (single and (shared or extended or guarded)),
            'region_single_mode')
    require(type(automatic) is bool and not (automatic and (single or shared or extended)),
            'region_automatic_mode')
    if automatic:
        decision = _automatic_region(initial, ticks, map_tasks)
        error = (decision.amplitude_error if isinstance(decision, single_contact.SingleContact)
                 else decision.base.amplitude_error)
    elif single:
        decision = single_contact.propose(initial, ticks, map_tasks=map_tasks)
        error = decision.amplitude_error
    elif shared:
        decision = region.propose_shared(initial, ticks, map_tasks=map_tasks)
        error = decision.base.amplitude_error
    elif guarded:
        decision = region.propose_guarded(initial, ticks, map_tasks=map_tasks)
        error = decision.nominal.base.amplitude_error
    elif extended:
        decision = region.propose_extended(initial, ticks, map_tasks=map_tasks)
        error = decision.base.amplitude_error
    else:
        decision = region.propose(initial, ticks, refine=True, resolve_conflict=True,
                                  map_tasks=map_tasks)
        error = decision.amplitude_error
    require(abs(error) <= 1.e-5 and decision.gap > 8.e-10
            and 0. < decision.threshold < 1., 'region_design_bounds')
    return RegionPlan(job['sha256'], ticks, decision)


def audit_shared_preflight(plan, job, request, identity, ready):
    """Check the shared branch before authorizing its isolated probe.

    At this point the contacts are installed but the channel capacitances
    and the LTZone are still nominal. The proposed scales and diagnostic
    threshold live in ready. Verify the applied model separately afterwards.
    """
    require(isinstance(plan.decision, region.SharedDecision), 'shared_preflight_request')
    return _audit_preflight(plan, job, request, identity, ready, single=False)


def audit_single_preflight(plan, job, request, identity, ready):
    """Match the one-contact proposal to the physical bank before the probe."""
    require(isinstance(plan.decision, single_contact.SingleContact)
            and type(request.get('middle_contacts')) is int
            and request['middle_contacts'] == 1, 'single_preflight_request')
    return _audit_preflight(plan, job, request, identity, ready, single=True)


def _audit_preflight(plan, job, request, identity, ready, *, single):
    require(plan.job_sha256 == job['sha256']
            and digest({k: v for k, v in job.items() if k != 'sha256'}) == plan.job_sha256
            and request == plan.request(), 'shared_preflight_request')
    graph = identity['model']
    require(identity['kind'] == 'semantic_model_identity' and identity['valid'] is True
            and identity['diagnostics'] == []
            and digest(graph) == identity['sha256'] == ready['revision'],
            'shared_preflight_identity')
    require(ready['controller_observations'] == 0 and ready['limit'] == .04
            and ready['middle'] == request['middle_scale']
            and ready['scale'] == request['distal_scale']
            and ready['threshold'] == request['threshold'], 'shared_preflight_settings')

    length, site = request['length'], request['site']
    contacts = {f'$.Dendrite1_{length}.ExcSynapse1': 86000000 if single else request['shared_resistance'],
                f'$.Dendrite1_{site}.ExcSynapse1': request['resistance'],
                '$.Dendrite1_1.ExcSynapse1': 86000000}
    if not single:
        contacts[f'$.Dendrite1_{site}.ExcSynapse2'] = request['resistance']
    ports = [b for b in graph['bindings'] if b['kind'] == 'stimulus_port']
    expected = [dict(kind='stimulus_port', slot='0', source='burst', target=p+':Input')
                for p in contacts]
    require(graph['stimulus_ports'] == [dict(id='burst', type='matrix_binary64')]
            and len(ports) == len(expected) and all(b in ports for b in expected),
            'shared_preflight_connections')
    nodes = {n['path']: n for n in graph['nodes']}
    sections = {f'$.Dendrite1_{i}' for i in range(1, length+1)}
    require(len(nodes) == len(graph['nodes'])
            and {'.'.join(p.split('.')[:2]) for p in nodes if p.startswith('$.Dendrite1_')}
            == sections
            and {p for p in nodes if p.startswith('$.Dendrite1_') and '.ExcSynapse' in p}
            == {p+'.ExcSynapse1' for p in sections} | set(contacts), 'shared_preflight_sites')

    def check(path, field, value):
        require(path in nodes and nodes[path]['frequency_hz'] == str(common.HZ),
                'shared_preflight_node')
        param = nodes[path]['parameters'].get(field, {})
        require(param.get('binding') is False and param.get('data') ==
                dict(type='binary64', value=pack('>d', value).hex()), 'shared_preflight_' + field)

    for path, resistance in contacts.items():
        check(path, 'Resistance', resistance)
    for path in sections | {'$.Soma1'}:
        for channel in ('.ExcChannel', '.InhChannel'):
            check(path + channel, 'Capacity', 25.e-12)
    check('$.LTZone', 'Threshold', 1.)
    return ready['revision']


def audit_region_reference(spec, target, run, plan, assembled_request, model):
    """Bind the physical recognition DATA to the preflight and both channel groups.

    The native fixture also exports a development threshold candidate. Never
    substitute that candidate for the unit-threshold calibration reference.
    """
    from .physical_model_data_evidence import audit_physical_model_data
    job = initial_job(spec, target, run)
    require(plan.job_sha256 == job['sha256'] and plan.ticks == window.decode(target).ticks
            and assembled_request == plan.request(), 'region_request_changed')
    single = isinstance(plan.decision, single_contact.SingleContact)
    if single:
        require(type(assembled_request.get('middle_contacts')) is int,
                'region_single_count')
    audit = audit_physical_model_data(model, frozen=True)
    require(audit['effective_threshold'] == 1. and 'threshold' not in model
            and 'source_model_data' in model and model['data_only']
            and model['certificate'] is None, 'region_reference_only')
    m = plan.layout.selected
    cfg = job['configuration']
    cfg['run_id'] = 'development/branch-region'
    cfg['composite_measurement']['maximum_total_primary_bytes'] = 1
    cfg['model']['allocated_cable_lengths'] = [plan.first_site]
    inputs = cfg['model']['inputs']
    inputs[0]['attachment'] = plan.first_site
    shared = isinstance(plan.decision, region.SharedDecision)
    if shared or isinstance(plan.decision, region.TipDecision):
        res = plan.decision.shared_resistance if shared else plan.decision.tip_resistance
        # Both labels refer to the same bank in shared mode.
        for i in range(2 if shared else 1):
            inputs[i]['resistance'] = res
            cfg['search']['bounds'][i].update(minimum_resistance=res, maximum_resistance=res)
    inputs[1]['attachment'] = m.length
    inputs[2].update(attachment=m.site, synapses=1 if single else 2, resistance=m.resistance)
    cfg['search']['bounds'][2].update(minimum_resistance=m.resistance,
                                      maximum_resistance=m.resistance)
    parameters = [dict(length=x['attachment'], resistance=x['resistance'],
                       synapses=x['synapses']) for x in inputs]
    require(model['configuration'] == cfg and model['parameters'] == parameters
            and model['implementation_id'] == job['implementation_id'],
            'region_reference_geometry')
    if shared or single:
        nodes = model['neuron']['graph']['identity']['model']['nodes']
        for site in ((m.length, m.site) if single else (m.length,)):
            prefix = f'$.Dendrite1_{site}.ExcSynapse'
            contacts = [n['path'] for n in nodes if n['path'].startswith(prefix)]
            require(contacts == [prefix + '1'], 'region_shared_contact')
    state = model['source_model_data']['capacitance_state']
    # The new extension is present in the physical model at nominal capacitance.
    scales = {'Dendrite1_' + str(j): (1. + m.distal if m.site < j <= m.length else
                                       1. + m.middle if 1 < j <= m.site else 1.)
              for j in range(1, plan.first_site + 1)}
    require(state['membrane_scales'] == scales and state['maximum_relative_change'] == .04
            and state['applied_model_revision'] == model['model_revision'],
            'region_reference_capacitances')
    return model['model_revision']

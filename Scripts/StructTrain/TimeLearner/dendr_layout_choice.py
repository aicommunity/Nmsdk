"""Choose a dendritic layout for the 20 kHz development fixture.

The untrained model and one target determine the route. An unsuccessful
fit stops there. The returned threshold is diagnostic only.
"""
from dataclasses import dataclass
from pathlib import Path

from . import common_dendritic_fit as fit
from . import dendr_four_sites as four
from . import dendr_region_design as region
from .dendr_single_contact import SingleContact
from .native_evidence import load, require


@dataclass(frozen=True)
class DevelopmentPlan:
    job_sha256: str
    ticks: tuple[int, ...]
    decision: SingleContact | region.SharedDecision | four.FourSiteDecision

    def request(self) -> dict:
        if isinstance(self.decision, four.FourSiteDecision):
            require(self.decision.placement.ticks == self.ticks, 'layout_target_mismatch')
            return self.decision.request()
        return fit.RegionPlan(self.job_sha256, self.ticks, self.decision).request()


def _separate(design):
    """Decide whether the first two pulses need distinct distal contacts."""
    if design['status'] != 'check':
        raise ValueError(design.get('reason') or 'initial design not admitted')
    count = design.get('count')
    if type(count) is not int or count not in (1, 2):
        raise ValueError("unsupported middle contact count")
    if count == 2:
        return False

    # A passive section contributes four ticks of mean delay. The reference
    # already includes one section. Allow half a section of rounding error.
    first, second = (row['tick'] for row in design['references'][:2])
    tip = design['parameters'][0]['length']
    projected = design['anchor'] - 4 * (tip - 1)
    midpoint = (first + second) / 2.
    if abs(projected - midpoint) <= 2:
        raise ValueError("ambiguous distal timing")
    return projected < midpoint


def fit_development(spec, target, run, preflight, *, map_tasks=map) -> DevelopmentPlan:
    """Audit the original model and fit a single layout with no fallback."""
    job = fit.initial_job(spec, target, run)
    preflight = Path(preflight)
    fit.audit_execution('preflight', preflight, job)
    initial = load(preflight / 'initial-state.json')
    ticks = fit.window.decode(target).ticks
    prepared = region._prepare(initial, ticks)
    if _separate(prepared[1]):
        placement = four._place(initial, ticks, prepared[1], map_tasks)
        decision = four._evaluate(placement, map_tasks)
    else:
        decision = fit._automatic_prepared(initial, ticks, prepared, map_tasks)
    error = (decision.base.amplitude_error if isinstance(decision, region.SharedDecision)
             else decision.amplitude_error)
    require(abs(error) <= 1.e-5 and decision.gap > 8.e-10
            and 0. < decision.threshold < 1., 'region_design_bounds')
    return DevelopmentPlan(job['sha256'], ticks, decision)

"""Dispatch the qualified first g06 document audit after package resources close."""
from pathlib import Path
import sys

OWN=Path(r'C:\Projects\nmsdk-axone-control\retained-postcal353-source-01')
sys.dont_write_bytecode=True;sys.path.insert(0,str(OWN))
import retained_recovery353 as control


def worker(b):
    own,policy=control.publication(b,OWN,__file__)
    assert policy['kind']=='axone_retained_postcal_independent_dispatch_protocol'
    assert policy['package_success_required'] is False and policy['package_job_closure_required'] is True
    assert policy['maximum_memory_bytes']==2*1024**3 and policy['maximum_wall_seconds']==28800
    control.closed_inputs(b,policy)
    assert b.available_memory()>=4*1024**3
    assert b.shutil.disk_usage(control.D).free>=64*1024**3
    # Only the output location changes. The accepted 352 source, recipe,
    # original input references, graph auditor and every scientific check stay
    # byte-identical. Its first actual audit was never entered by parent352.
    b.OUT=control.D/'Reviews/retained-postcal353-01'
    return b.audit()


def main():
    b=control.base()
    if sys.argv[1:]==['--worker']:return worker(b)
    assert not sys.argv[1:]
    own=control.read(OWN/'source.json');assert control.record(__file__)==own['entry_record']
    return control.run_owned(b,Path(__file__),control.C/'retained-postcal353-owner-01',
        control.D/'Reviews/retained-postcal353-01',control.D/'Reviews/retained-postcal353-job-01',
        memory=2*1024**3,wall=28800,maximum_bytes=64*1024**2)


if __name__=='__main__':raise SystemExit(main())

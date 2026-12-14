"""Account for the failed vctip lifecycle without promoting its build owner.

This admits only a read-only physical artifact audit. Compiler return codes,
the complete listing and every source/runtime byte remain separate evidence.
It never calls the naturally-closed-build gate with fabricated positive data.
"""
import copy
from pathlib import PureWindowsPath

import full_bound_p7_repaired_artifacts as artifacts

PID=10864
FT='134413132858674893'
JOB=r'Local\AxoneWorker-d77fbb6e-a394-479a-83e2-1aa5f9febb1a'
HELPER=dict(pid=1432,creation_filetime='134413136527878565',
    executable=r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\vctip.exe')
CONSOLE=dict(pid=13804,creation_filetime='134413132858738565',executable=r'C:\Windows\System32\conhost.exe')
NEGATIVE_PROOF=dict(path=str(artifacts.PROOF),bytes=2004,
    sha256='aa0852b8b0cc4b4791c153bc01cacc2af19633644d8f1f236c404cf116452ae8')
NEGATIVE_OWNER=dict(path=str(artifacts.OWNER),bytes=1264,
    sha256='8a7e05f971ab3ed4e28e8db809adf8e37bb7f5855c0bfc50fd60ebbcaba16a86')


def need(value,reason):
    if not value:raise ValueError('retained_P7_codegen_'+reason)


def origin(owner,proof,identity,timeout,lifecycle,compiled,linked,listing):
    """The known negative origin is accepted only as a negative origin."""
    job=owner['owned_job']
    need(owner.get('complete') is False and owner.get('finished') is True and
         owner.get('models_executed') is False and owner.get('scientific_P7_admitted') is False and
         owner.get('verification')==NEGATIVE_PROOF,'unpromoted_negative_owner')
    need(job['execution']=='descendants_remaining' and job['validity']=='valid' and
         type(job['returncode']) is int and job['returncode']==1 and
         job['all_processes_closed'] is True and job['descendants_terminated'] is True and
         job['descendants_at_main_exit']==job['job_pids_after_main_signal']==[HELPER['pid']] and
         job['job_name']==JOB and job['process_times']['creation_filetime']==FT,'exact_terminal_origin')
    need(identity['pid']==PID and identity['creation_filetime']==FT and identity['job_name']==JOB,
         'original_worker_identity')
    need(proof.get('complete') is False and proof.get('finished') is True and
         proof.get('compiler_executed') is True and proof.get('models_executed') is False and
         proof.get('scientific_P7_admitted') is False and
         proof.get('error','').rstrip().endswith('RuntimeError: compiler_nonconsole_auxiliary_natural_exit_wait_expired'),
         'original_wait_failure')
    need(timeout.get('kind')=='axone_compiler_auxiliary_wait_expired' and timeout.get('worker_pid')==PID and
         timeout.get('observed_nonconsole_auxiliary_identities')==[HELPER] and
         timeout.get('last_nonconsole_auxiliaries')==[HELPER] and timeout.get('identity_query_errors')==[] and
         timeout.get('console_hosts_deferred_to_enclosing_owned_worker')==[CONSOLE] and
         timeout.get('identities_captured_from_retained_process_handles') is True and
         timeout.get('processes_terminated_by_this_helper') is False,'exact_vctip_only_wait')
    need(lifecycle.get('kind')=='axone_compiler_auxiliary_lifecycle' and
         lifecycle.get('operation_completed') is True and lifecycle.get('processes_terminated_by_this_scope') is False and
         lifecycle.get('entire_job_closure_still_required') is True and 'operation_error' not in lifecycle and
         lifecycle.get('observation_error')==dict(type='RuntimeError',message='compiler_nonconsole_auxiliary_natural_exit_wait_expired'),
         'completed_operation_and_failed_observation')
    need(type(compiled.get('returncode')) is int and type(linked.get('returncode')) is int and
         compiled['returncode']==linked['returncode']==0,'successful_compiler_and_linker')
    need(listing.get('complete') is True and listing.get('scientific_cases')==16740 and
         listing.get('control_cases')==11 and listing.get('total_cases')==16751 and
         listing.get('listing_filter_only') is True and listing.get('test_bodies_executed') is False and
         listing.get('scientific_P7_admitted') is False and listing.get('parent_evidence_admission_performed') is False and
         listing.get('exact_inventory_sha256')=='d763993143f86a4c7588ec52e477b29983215e3bedd7a4488643e561255f555c',
         'full_listing_without_model_bodies')
    return dict(original_build_owner_complete=False,original_build_natural_closure=False,
        original_build_execution=job['execution'],original_forced_helper=copy.deepcopy(HELPER),
        compiler_returncode=0,linker_returncode=0,listed_scientific_conditions=16740,
        read_only_physical_audit_allowed=True,models_executed=False,scientific_P7_admitted=False)


def references(policy):
    need(policy['negative_owner']==NEGATIVE_OWNER and policy['negative_proof']==NEGATIVE_PROOF,
         'exact_negative_origin_bytes')
    need(PureWindowsPath(policy['worker_identity']['path'])==artifacts.JOB_IDENTITY,'worker_record_location')
    for key,name in (('timeout','compiler-auxiliary-timeout.json'),('lifecycle','compiler-auxiliary-lifecycle.json')):
        need(PureWindowsPath(policy[key]['path'])==artifacts.BUILD/name,'origin_record_location')
    return [policy[key] for key in ('negative_owner','negative_proof','worker_identity','timeout','lifecycle')]

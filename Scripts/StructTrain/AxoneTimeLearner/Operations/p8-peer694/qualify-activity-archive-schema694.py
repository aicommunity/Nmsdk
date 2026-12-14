"""Binding schema tests only; no fabricated fixture becomes scientific evidence."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer694-source-01')
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('archive694_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_activity_archive_binding_schema_qualification' and P['Native_allowed'] is False,
             'metadata_fixture_only')
ctx=support.PeerControl(694,Path(__file__),P,source_files=7)


def worker():
    result=dict(complete=False,Native_executed=False,new_reservations_created=False,first_claim_consumed=False,
        activity_archive_contract_qualified=False,actual_closed_activity_archive_read=False)
    try:
        own,_=ctx.declaration()
        import p8_activity_case_archive as contract
        fixture=dict(kind='axone_P8_activity_execution_bindings',schema_version=1,execution_node='AQUA3060',
            scientific_completion_attested=False,cases=[dict(attempt_id='metadata-only-test',case_id='metadata-only-case',
            owner_identity=dict(pid=1,creation_filetime='1',job_name='metadata-only-owner'),
            native_identity=dict(pid=2,creation_filetime='2',job_name='metadata-only-native'),
            admission=dict(attempt_id='metadata-only-test',case_id='metadata-only-case',method='activity_plastic',
                           execution_node='AQUA3060'))])
        path=ctx.out/'synthetic-binding.json';support.save(path,fixture)
        support.need(contract.bindings(path,trusted_record=support.record(path))==fixture,'typed_fixture_binding')
        faults=[]
        edits=[('schema',lambda v:v.__setitem__('schema_version',2)),
            ('node',lambda v:v.__setitem__('execution_node','MINIPC')),
            ('method',lambda v:v['cases'][0]['admission'].__setitem__('method','teacher_plastic')),
            ('case',lambda v:v['cases'][0]['admission'].__setitem__('case_id','another-case')),
            ('same_actor',lambda v:v['cases'][0].__setitem__('native_identity',v['cases'][0]['owner_identity'])),
            ('scientific_completion',lambda v:v.__setitem__('scientific_completion_attested',True))]
        for label,edit in edits:
            value=copy.deepcopy(fixture);edit(value);target=ctx.out/(label+'.json');support.save(target,value)
            try:contract.bindings(target,trusted_record=support.record(target))
            except ValueError:faults.append(label)
            else:raise ValueError('accepted_binding_fault_'+label)
        try:contract.bindings(path,trusted_record=dict(bytes=1,sha256='0'*64))
        except ValueError:faults.append('untrusted_bytes')
        else:raise ValueError('accepted_untrusted_binding')
        support.need(len(faults)==7,'all_binding_faults_rejected')
        # Loading the actual sealer proves only that the new dispatch imports;
        # no archive, pointer or quantity commit is produced here.
        support.load('activity694_sealer',OWN/'Seal-Server15Attempt.py')
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            binding_schema_qualified=True,synthetic_metadata_fixture_only=True,faults_rejected=faults,
            archive_contract_source=support.record(OWN/'p8_activity_case_archive.py'),
            whole_terminal_and_capture_tests_still_required=True,scientific_dispatch_admitted=False)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

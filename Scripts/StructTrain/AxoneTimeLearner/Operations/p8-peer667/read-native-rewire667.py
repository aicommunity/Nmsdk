"""Independent closed666 cold graph reader; no Native, calculations or training."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer667-source-01'
spec=importlib.util.spec_from_file_location('reader667_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_closed666_independent_reader' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['physical_calculations_allowed'] is P['automatic_retry_allowed'] is False and
    P['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=600),'finite667_read_only_scope')
ctx=support.PeerControl(667,Path(__file__),P,source_files=4)
CURRENT='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-closed666/'
OLD='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-symmetric493-accepted/files/'
OUT=D/'Reviews/p8-native-rewire667-independent-reading-01'


def inspect(study):
    support.need(study['kind']=='axone_p8_symmetric_M4_construction' and study['complete'] is True and
                 study['physical_calculations']==0,'cold_complete_zero_calculation')
    support.need([r['receiver_count'] for r in study['reports']]==[1,2,4,8,16],'exact_ordered_five_rosters')
    total=0
    for report in study['reports']:
        count=report['receiver_count'];bindings=report['bindings']['receivers'];audits=report['dependencies']
        support.need(report['physical_calculations']==0 and report['common_stem_nodes']==1 and
            report['private_nodes_per_path']==3 and report['paths_per_receiver']==4 and len(bindings)==len(audits)==count,'cold_roster_shape')
        ids=['R%02d'%i for i in range(1,count+1)]
        support.need([r['id'] for r in bindings]==[r['receiver_id'] for r in audits]==ids,'ordered_receiver_audits')
        ports=[];changes=[]
        for binding,entry in zip(bindings,audits):
            a=entry['audit'];paths=binding['paths']
            support.need(len(paths)==4 and len({p['id'] for p in paths})==4,'four_unique_paths')
            ports.extend(p['port'] for p in paths)
            support.need(a['kind']=='axone_tree_dependency_audit' and a['complete'] is True and a['feed_forward_safe'] is True and
                a['affected_receivers']==[binding['receiver']] and a['receivers_discovered']==count and
                a['has_cycle_between_conservative_groups'] is a['has_receiver_feedback_to_axon_or_source'] is False and
                a['model_calculated'] is a['model_edited'] is a['model_reset'] is False and
                len(a['changed_objects'])==len(set(a['changed_objects']))==4 and
                all(p.startswith('Axon.') and p.endswith('.Delay1') for p in a['changed_objects']) and
                a['native_listeners_checked']>0 and a['property_edges_read']>0,'complete_private_native_dependency')
            changes.extend(a['changed_objects']);total+=1
        support.need(len(ports)==len(set(ports))==4*count and len(changes)==len(set(changes))==4*count,'private_ports_and_delay_objects_disjoint')
    support.need(total==31,'all31_receiver_audits')
    return dict(rosters=[1,2,4,8,16],receiver_audits=total,private_paths=124,physical_calculations=0)


def worker():
    value=dict(complete=False,Native_executed=False,physical_calculations=0,full_P8_accepted=False,
               numerical_compatibility_proven=False,new_scientific_claim_created=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        def blob(prefix,name):return ctx.blob(ctx.receiver/'Bin',own['bin_commit'],prefix+name)
        def exact(path,name):
            data=Path(path).read_bytes();support.need(data==blob(CURRENT,name),'exact_closed666_'+name);return json.loads(data)
        primary=D/'Reviews/p8-native-rewire666-construction-01'
        owner=exact(C/'p8-peer666-aqua3060-01/owner.json','owner.json')
        verified=exact(C/'p8-peer666-aqua3060-01/verification.json','worker-verification.json')
        support.need(support.natural(owner) and verified['complete'] is True and verified['construction_checks_passed'] is True and
            verified['scientific_claims_unchanged'] is True,'closed_passed666')
        gate=exact(primary/'native-gate/result.json','native-gate-result.json')
        native=exact(primary/'native-gate/process/result.json','native-gate-process-result.json')
        support.need(support.natural(native) and gate['assertion_status']=='passed' and gate['validity']=='valid','closed_native666')
        study=exact(primary/'native-gate/native/P8ScientificBuild/study.json','native-gate-native-P8ScientificBuild-study.json')
        inventory=json.loads(blob(CURRENT,'retained-file-inventory.json'))
        for row in inventory:
            relative=Path(row['name']);support.need(not relative.is_absolute() and '..' not in relative.parts,'retained_relative')
            expected={k:row[k] for k in ('bytes','sha256')}
            support.need(support.record(primary/relative)==expected and support.record(D/'Reviews/p8-native-rewire666-closed-01/primary'/relative)==expected,'retained666_exact')
        reading=inspect(study)
        controls=[]
        for name in ('missing_roster','wrong_receiver','fake_calculation','incomplete_native','duplicate_delay','feedback'):
            bad=copy.deepcopy(study)
            if name=='missing_roster':bad['reports'].pop()
            elif name=='wrong_receiver':bad['reports'][1]['dependencies'][0]['audit']['affected_receivers']=['Receiver_R02']
            elif name=='fake_calculation':bad['physical_calculations']=1
            elif name=='incomplete_native':bad['reports'][0]['dependencies'][0]['audit']['complete']=False
            elif name=='duplicate_delay':bad['reports'][1]['dependencies'][1]['audit']['changed_objects']=bad['reports'][1]['dependencies'][0]['audit']['changed_objects']
            else:bad['reports'][0]['dependencies'][0]['audit']['has_receiver_feedback_to_axon_or_source']=True
            try:inspect(bad)
            except Exception:controls.append(name)
            else:raise RuntimeError('fault accepted: '+name)
        previous=json.loads(blob(OLD,'reader493-verification.json'))
        support.need(previous['complete'] is True and previous['reading']['complete'] is True and previous['controls_run']==6,'accepted_old493_reader')
        baseline_path=Path(previous['actual_native_output']['path'])
        support.need(support.record(baseline_path)=={k:previous['actual_native_output'][k] for k in ('bytes','sha256')},'actual493_exact_reader_reference')
        baseline=json.loads(blob(OLD,'actual493-build-study.json'))
        support.need(baseline==support.read(baseline_path) and baseline['complete'] is True and baseline['physical_calculations']==0 and
            [r['receiver_count'] for r in baseline['reports']]==[1,2,4,8,16],'accepted493_actual_study')
        comparisons=[]
        for before,after in zip(baseline['reports'],study['reports']):
            comparisons.append(dict(receiver_count=after['receiver_count'],bindings_equal=before['bindings']==after['bindings'],
                fingerprints_equal=before['fingerprints']==after['fingerprints'],before=before['fingerprints'],after=after['fingerprints']))
        value.update(complete=True,reading=reading,controls=controls,controls_run=len(controls),retained_files_read=len(inventory),
            comparisons=comparisons,all_initial_physical_fingerprints_equal=all(r['fingerprints_equal'] and r['bindings_equal'] for r in comparisons),
            producer_root=own['root_commit'],baseline=previous['actual_native_output'])
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
"""Read every Store5 case artifact, preserving failed and partial outcomes.

Caller supplies a sealed file inventory and closed JUnit/runtime evidence.
This layer never claims that stored file bytes alone attest process ownership.
"""
import copy
from pathlib import Path
import re

from Scripts.StructTrain.AxoneTimeLearner.durable_arbor_store_reading import (
    audit_window, check_record, integer, raw_file, regular, sha, strict_json, unpack, need)
from Scripts.StructTrain.AxoneTimeLearner.native23_calibration_reading import native_design, identity as threshold_identity
from Scripts.StructTrain.AxoneTimeLearner.native_threshold_proposal_reading import audit_series_characterization

DECLARATION_IDS = (
    'AxoneArborCalibrationDeclaration.ExposesIndependentWholePacketsBeforeCapture',
    'AxoneArborCalibrationDeclaration.RejectsForeignPacketAndWrongPhaseBeforeAnyObservation',
    'AxoneArborCalibrationDeclaration.UsesDeclaredDurationAtEveryCompletePass')
REOPEN = 'AxoneArborObservationStoreCheck.ReopensRealJointCalDataAndRejectsCorruptColdCopies'
PARTIAL = 'AxoneArborObservationStoreCheck.RetainsPartialCaptureWithoutAdmittingItAsCalibration'
EXPECTED = (*DECLARATION_IDS, REOPEN, PARTIAL)


def load(path):
    return strict_json(raw_file(Path(path), 8*1024**2))


def files(root):
    root = Path(root)
    regular(root, directory=True)
    result = {}
    for path in sorted(root.rglob('*')):
        regular(path, directory=path.is_dir())
        if path.is_file():
            need(len(result) < 50000, 'case_file_budget')
            raw = raw_file(path, 512*1024**2)
            result[path.relative_to(root).as_posix()] = dict(bytes=len(raw), sha256=sha(raw))
    return result


def requests(declaration, phase, ordinal):
    trial = declaration['trials'][ordinal % len(declaration['trials'])]
    return [dict(receiver_id=r['receiver_id'],run_id=declaration['run_id']+'/'+phase+'/'+r['receiver_id'],
        trial_id='window'+str(ordinal),sample_id=trial['sample_id'],
        label='target' if trial['sample_id'] == r['target_sample_id'] else 'foil',
        pattern_isi=trial['pattern_isi'],source_ticks=trial['source_ticks'],
        frequency_hz=declaration['frequency_hz'],end_tick=declaration['end_tick'],
        soma_channels=declaration['soma_channels']) for r in declaration['recipients']]


def values(root, reference):
    """Only called after419 has verified all compressed and uncompressed bytes."""
    manifest = load(root/reference/'manifest.json')
    result = []
    for member in manifest['members']:
        raw = raw_file(root/reference/member['file'],512*1024**2)
        check_record(member,raw,512*1024**2)
        result.append(unpack(raw,member['json_bytes'],member['json_sha256'],128*1024**2))
    return result


def store_report(root, report, expected_windows):
    need(report['kind'] == 'axone_arbor_observation_store' and report['schema_version'] == 1 and
         report['faulted'] is False and Path(report['root']).resolve() == root.resolve() and
         report['compression'] == 'qt_qcompress_zlib_v1' and
         integer(report['stored_windows'],1024,1) == len(expected_windows) and
         report['in_memory_observation_history_retained'] is False and
         report['full_window_members_audited_on_each_primary_load'] is False and
         report['classification_evaluated'] is False and report['full_P8_accepted'] is False,
         'store_report_scope')
    declarations = report['declarations']
    need(type(declarations) is list and len(declarations) == len(expected_windows), 'store_report_declarations')
    expected_names = {'store.json'}
    seen = set()
    for row in declarations:
        ref = row['window_reference']
        need(ref in expected_windows and ref not in seen and row['store_attempted'] is True and
             (row['phase'],row['ordinal']) == expected_windows[ref], 'store_report_window_binding')
        seen.add(ref)
        manifest = load(root/ref/'manifest.json')
        need(row['declaration'] == manifest['declaration'], 'store_report_declaration_binding')
        expected_names.add(row['declaration']['file'])
        expected_names.add(ref)
    need({p.name for p in root.iterdir()} == expected_names, 'store_root_namespace')
    actual = files(root)
    need(integer(report['written_files'],50000,1) == len(actual) and
         integer(report['written_bytes'],32*1024**3,1) == sum(r['bytes'] for r in actual.values()),
         'store_report_file_accounting')
    return dict(complete=True,files=len(actual),bytes=sum(r['bytes'] for r in actual.values()))


def threshold_images(summary, windows):
    """Actual revisions are already independently bound by419 for every window."""
    edits = summary['threshold_edits']
    active = [r for r in summary['recipients'] if r['state'] not in ('NoMeasuredGap','BudgetExhausted')]
    need([e['receiver_id'] for e in edits] == [r['receiver_id'] for r in active], 'threshold_edit_roster')
    for i, recipient in enumerate(summary['recipients']):
        images = [w[i+1]['physical']['model_before'] for w in windows]
        if recipient['state'] in ('NoMeasuredGap','BudgetExhausted'):
            need(all(image == images[0] for image in images), 'inactive_receiver_changed')
            continue
        edit = next(e for e in edits if e['receiver_id'] == recipient['receiver_id'])
        before, after = edit['before'], edit['after']
        _, before_parameter, first = threshold_identity(before)
        _, after_parameter, final = threshold_identity(after)
        need(edit['only_parameter'] == 'LTZone.Threshold' and
             first == edit['initial_threshold'] == recipient['initial_threshold'] and
             final == edit['proposed_threshold'] == recipient['current_threshold'] == recipient['proposal']['threshold'],
             'threshold_edit_values')
        restored_parameter = copy.deepcopy(after_parameter)
        restored_parameter['data']['value'] = before_parameter['data']['value']
        need(restored_parameter == before_parameter, 'threshold_parameter_metadata')
        restored = copy.deepcopy(after['model'])
        node, = [n for n in restored['nodes'] if n['path'] == '$.LTZone']
        node['parameters']['Threshold'] = copy.deepcopy(before_parameter)
        need(restored == before['model'] and len(images) >= 4 and
             all(v == before for v in images[:2]) and all(v == after for v in images[2:]),
             'threshold_images_not_bound_to_windows')
    return dict(complete=True,actual_threshold_edits=len(edits),
                only_declared_threshold_parameter_changed=True,
                all_window_composite_revisions_bound_to_persisted_images=True)


def primary(root, summary, report):
    design = native_design(2,soma_channels=2)
    journal = summary['journal']
    need(type(journal) is list and len(journal) in (2,4,6), 'primary_complete_passes')
    windows, audited, raw_windows, expected = {}, [], [], {}
    for ordinal, row in enumerate(journal):
        phase = ('Characterization','Candidate','Confirmation')[ordinal//2]
        ref = row['window_reference']
        need(type(ref) is str and re.fullmatch('[0-9a-f]{64}',ref) and ref not in windows,
             'primary_unique_window_reference')
        checked = audit_window(root,ref,requests=requests(design,phase,ordinal),phase=phase,ordinal=ordinal)
        need(checked['calibration_loadable'] is True and checked['physical']['physical_binding_complete'],
             'primary_window_not_calibration_loadable')
        packet = values(root,ref)
        windows[ref] = [v['native'] for v in packet[1:]]
        raw_windows.append(packet)
        audited.append(checked)
        expected[ref] = (phase,ordinal)
    accounting = store_report(root,report,expected)
    series = audit_series_characterization(summary,windows,design)
    edits = threshold_images(summary,raw_windows)
    return dict(complete=True,window_audits=audited,calibration=series,threshold_edits=edits,
                store_accounting=accounting,first_reference=journal[0]['window_reference'],
                full_native_frames_read=series['full_frames_read'],
                physical_binding_complete=True,full_P8_accepted=False)


def copy_inventory(root, reference):
    """The fixture intentionally clones only the first complete window."""
    manifest = load(root/reference/'manifest.json')
    names = ['store.json',manifest['declaration']['file'],reference+'/manifest.json']
    names += [reference+'/'+m['file'] for m in manifest['members']]
    return {name:dict(bytes=len(raw),sha256=sha(raw)) for name in names
            for raw in [raw_file(root/name,512*1024**2)]}


def cold_copies(folder, root, reference):
    expected = copy_inventory(root,reference)
    design = native_design(2,soma_channels=2)
    q = requests(design,'Characterization',0)
    suffixes = dict(relocated='relocated-cold-copy',corrupt='corrupt-cold-copy',
        missing='missing-cold-copy',manifest='changed-manifest-copy',header='changed-header-copy',
        extra='foreign-member-copy')
    out = {}
    receiver = reference+'/0.receiver.json.z'
    for kind, suffix in suffixes.items():
        clone = folder/suffix
        actual = files(clone)
        wanted = copy.deepcopy(expected)
        reason = None
        if kind == 'corrupt':
            original = raw_file(root/receiver,512*1024**2)
            bad = raw_file(clone/receiver,512*1024**2)
            need(bad[:-1] == original[:-1] and bad[-1] == original[-1]^1, 'cold_corruption_not_exact')
            wanted[receiver] = dict(bytes=len(bad),sha256=sha(bad));reason = 'file_record'
        elif kind == 'missing':
            wanted[receiver+'.deliberately-absent'] = wanted.pop(receiver);reason = 'window_namespace'
        elif kind in ('manifest','header'):
            name = reference+'/manifest.json' if kind == 'manifest' else 'store.json'
            original = raw_file(root/name,512*1024**2)
            bad = raw_file(clone/name,512*1024**2)
            need(bad == original+b'\n', 'cold_appended_bytes_not_exact')
            wanted[name] = dict(bytes=len(bad),sha256=sha(bad))
            reason = 'manifest_reference' if kind == 'manifest' else 'file_record'
        elif kind == 'extra':
            wanted[reference+'/undeclared.tmp'] = dict(bytes=1,sha256=sha(b'x'));reason = 'window_namespace'
        need(actual == wanted, 'cold_copy_changed_more_than_declared_'+kind)
        try:
            reading = audit_window(clone,reference,requests=q,phase='Characterization',ordinal=0)
        except ValueError as error:
            need(reason is not None and reason in str(error), 'cold_refusal_wrong_reason_'+kind)
            out[kind] = dict(complete=True,expected_refusal=True,reason=str(error),exact_delta_verified=True)
        else:
            need(reason is None and reading['calibration_loadable'], 'cold_corruption_accepted_'+kind)
            out[kind] = dict(complete=True,expected_refusal=False,exact_relocated_bytes_verified=True,
                             full_native_frames_read=reading['physical']['full_native_frames_read'])
    return out


def read_reopen(folder):
    fixture = load(folder/'store-fixture.json')
    need(fixture == dict(kind='axone_arbor_store_engineering_fixture',source_M=2,
                         frequency_hz=2000,full_P8_accepted=False), 'engineering_fixture_scope')
    root = folder/'primary-store'
    result = primary(root,load(folder/'joint-calibration-summary.json'),load(folder/'durable-store-summary.json'))
    result['cold_copies'] = cold_copies(folder,root,result['first_reference'])
    for name in ('budget-refusal-store','inconsistent-common-packet-store'):
        path = folder/name
        need(set(files(path)) == {'store.json'}, 'guard_store_wrote_unexpected_files')
        header = load(path/'store.json')
        need(header['kind'] == 'axone_arbor_observation_store' and
             header['maximum_files'] == (1 if name == 'budget-refusal-store' else 50000),
             'guard_store_header')
    need({p.name for p in folder.iterdir()} == {'store-fixture.json','primary-store',
        'joint-calibration-summary.json','durable-store-summary.json','relocated-cold-copy',
        'corrupt-cold-copy','missing-cold-copy','changed-manifest-copy','changed-header-copy',
        'foreign-member-copy','budget-refusal-store','inconsistent-common-packet-store'}, 'reopen_case_namespace')
    result.update(engineering_fixture_only=True,full_P8_accepted=False,
                  declaration_call_order_requires_compiled_source_and_junit=True)
    return result


def read_partial(folder):
    fixture = load(folder/'store-fixture.json')
    need(fixture == dict(kind='axone_arbor_store_engineering_fixture',source_M=2,
                         frequency_hz=2000,full_P8_accepted=False), 'partial_fixture_scope')
    root = folder/'partial-store'
    report = load(folder/'partial-store-summary.json')
    declarations = report['declarations']
    need(len(declarations) == 1, 'partial_single_window')
    reference = declarations[0]['window_reference']
    design = native_design(1,soma_channels=2)
    result = audit_window(root,reference,requests=requests(design,'Characterization',0),
                         phase='Characterization',ordinal=0)
    need(result['calibration_loadable'] is False and not result['physical']['physical_binding_complete'],
         'partial_promoted_to_calibration')
    packet = values(root,reference)
    need(packet[0]['samples'] == 6 and packet[0]['capture_complete'] is False and
         len(packet) == 2 and packet[1]['native']['complete'] is False and
         len(packet[1]['native']['samples']) == 6, 'partial_declared_prefix')
    accounting = store_report(root,report,{reference:('Characterization',0)})
    need({p.name for p in folder.iterdir()} == {'store-fixture.json','partial-store-summary.json','partial-store'},
         'partial_case_namespace')
    return dict(complete=True,window=result,store_accounting=accounting,partial_samples_retained=6,
                calibration_loadable=False,physical_binding_complete=False,full_P8_accepted=False)


def audit_cases(native_root, file_names, junit):
    """Account every artifact; a negative JUnit never becomes a positive model."""
    native_root = Path(native_root)
    need(type(file_names) is list and len(file_names) == len(set(file_names)) and
         set(files(native_root)) == set(file_names), 'sealed_native_file_roster')
    by_case = {name:[] for name in EXPECTED}
    unassigned = []
    for name in file_names:
        matched = False
        for case in (REOPEN,PARTIAL):
            prefix = 'AxoneNativeProbe/'+case.split('.')[1]+'/'
            if name.startswith(prefix):
                by_case[case].append(name);matched = True;break
        if not matched:unassigned.append(name)
    results = []
    for test_id in EXPECTED:
        cpp_rows = junit['rows'].get(test_id,[])
        cpp = cpp_rows[0] if len(cpp_rows) == 1 else None
        row = dict(test_id=test_id,original_junit=cpp,artifacts=len(by_case[test_id]),
                   native_assertion_passed=cpp['passed'] if cpp else None,available_evidence_reading_complete=False)
        try:
            if test_id in DECLARATION_IDS:
                need(not by_case[test_id], 'pure_declaration_has_artifacts')
                reading = dict(complete=True,evidence_scope='compiled_source_and_cpp_junit_only',
                               physical_observation_available=False)
            else:
                folder = native_root/'AxoneNativeProbe'/test_id.split('.')[1]
                reading = read_reopen(folder) if test_id == REOPEN else read_partial(folder)
            row.update(reading=reading,available_evidence_reading_complete=True)
        except (ValueError,TypeError,KeyError,OSError,ArithmeticError,IndexError) as error:
            row['reading_error'] = type(error).__name__+': '+str(error)
        results.append(row)
    cpp_passed = (not junit['parse_error'] and not junit['missing'] and not junit['unexpected'] and
                  not junit['duplicates'] and all(row['native_assertion_passed'] is True for row in results))
    available = not unassigned and all(row['available_evidence_reading_complete'] for row in results)
    return dict(complete=True,accounting_complete=True,declared_cases=5,cases=results,
                available_evidence_reading_complete=available,original_cpp_assertions_all_passed=cpp_passed,
                unassigned_artifacts=unassigned,all_case_expectations_met=cpp_passed and available,
                physical_ownership_attested=False,terminal_waveforms_reconstructed=False,
                classification_evaluated=False,full_P8_accepted=False,models_executed_by_reader=False)

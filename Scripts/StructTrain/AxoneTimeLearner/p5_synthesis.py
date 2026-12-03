"""Read accepted P5 reports and only the initial/final primary metadata."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path, PurePosixPath
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical

SPANS=(25,50,100,200,480)
METHODS=('managed','teacher_plastic','teacher_frozen','activity_plastic','activity_frozen')
STATES=('uniform','hetero')
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'


def need(value,why):
    if not value:raise ValueError('p5_synthesis_'+why)


def sha(raw):return hashlib.sha256(raw).hexdigest()
def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def read(path):return json.loads(Path(path).read_bytes())


def member(root,name):
    need(type(name) is str and name and not PurePosixPath(name).is_absolute() and '\\' not in name and ':' not in name and
        all(p not in ('','..','.') for p in name.split('/')),'relative_archive_member')
    p=root/name
    need(all(not v.is_symlink() and not v.is_junction() for v in [p,*p.parents]),'archive_reparse_point')
    p=p.resolve(strict=True);need(p.is_relative_to(root),'archive_member_escape');return p


class Archive:
    """Verify a sealed manifest and selected members, not a fresh full raw audit."""
    def __init__(self,data,path,digest,native=False):
        self.data=data;self.path=member(data,path);need(self.path.is_relative_to(data/'Seals'),'pointer_scope')
        self.pointer_raw=self.path.read_bytes();self.pointer=json.loads(self.pointer_raw);p=self.pointer
        need(p['archive_id']==ARCHIVE and p['volume_serial']=='CC129017' and p['manifest']['sha256']==digest,'bound_archive_identity')
        self.manifest_path=member(data,p['manifest_relative']);self.manifest_raw=self.manifest_path.read_bytes()
        need(len(self.manifest_raw)==p['manifest']['bytes'] and sha(self.manifest_raw)==digest,'manifest_bytes_changed')
        self.manifest=json.loads(self.manifest_raw);m=self.manifest;s=p['status']
        need(m['attempt_relative']==p['attempt_relative'] and m['status']==s and m['archive_id']==ARCHIVE and
            m['volume_serial']=='CC129017' and type(m['files']) is dict and len(m['files'])==p['file_count']==m['file_count'],
            'manifest_pointer_scope')
        if native:
            evidence=s.get('process_evidence',{})
            need(s.get('role')=='native' and s.get('complete') is True and s.get('native_checks_passed') is True and
                s.get('validity')=='valid' and s.get('process_closure')=='bound_windows_job_closed' and
                evidence.get('runtime_provenance')=='loaded_files_captured' and evidence.get('cooperative_capture')=='completed',
                'original_closed_native_required')
        else:need(s.get('role')=='analysis' and s.get('analysis_complete') is True,'original_accepted_analysis_required')
        self.folder=member(data,p['attempt_relative']);self.selected={}
    def bytes(self,name):
        need(name in self.manifest['files'],'member_absent_from_sealed_manifest');path=member(self.folder,name);raw=path.read_bytes()
        rec=dict(bytes=len(raw),sha256=sha(raw));need(rec==self.manifest['files'][name],'selected_primary_member_changed')
        self.selected[name]=rec;return raw
    def document(self,name):return json.loads(self.bytes(name))
    def close(self):
        need(self.path.read_bytes()==self.pointer_raw and self.manifest_path.read_bytes()==self.manifest_raw,'archive_changed_during_read')
        return dict(pointer=self.path.relative_to(self.data).as_posix(),manifest_sha256=sha(self.manifest_raw),
            selected_members=len(self.selected),selected_stored_bytes=sum(v['bytes'] for v in self.selected.values()),
            full_raw_archive_reaudited=False)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def identities():return {f'span{s}_{state}_{method}' for s in SPANS for state in STATES for method in METHODS}


def metrics(initial,final):
    need(len(initial)==len(final)==4,'eight_initial_and_final_observations')
    reference=final[3]['observation'];anchor=reference['peaks'][3];origin=reference['stimuli'][0]['time'];values=[]
    for i,capture in enumerate(final):
        o=capture['observation'];p=o['peaks'][i];target=initial[i]['observation']['peaks'][i]['raw_potential']
        need(o['valid'] is True and o['complete'] is True and o['sample_count']==30001 and p['validity']=='valid' and
            all(type(v) in (float,int) and math.isfinite(v) for v in [p['time'],p['plateau_end'],target,p['raw_potential']]) and
            p['plateau_end']>=p['time'] and target!=0.,'valid_complete_finite_final_peak')
        low=p['time']-o['stimuli'][0]['time']-(anchor['plateau_end']-origin)
        high=p['plateau_end']-o['stimuli'][0]['time']-(anchor['time']-origin)
        values.append(dict(path=i+1,time_from_first_source_ms=1000*(p['time']-o['stimuli'][0]['time']),
            timing_low_ms=1000*low,timing_high_ms=1000*high,
            relative_amplitude_error_percent=100*(p['raw_potential']-target)/abs(target)))
    timing=max(max(abs(v['timing_low_ms']),abs(v['timing_high_ms'])) for v in values)
    amplitude=max(abs(v['relative_amplitude_error_percent']) for v in values)
    return dict(final_peaks=values,timing_interval_max_ms=timing,amplitude_error_max_percent=amplitude,
        source_front_ticks=[round(e['relative_to_trial_start']*20000) for e in reference['stimuli']])


def validate_rows(rows):
    need(type(rows) is list and len(rows)==len({r['id'] for r in rows})==50 and {r['id'] for r in rows}==identities(),
        'all_fifty_unique_rows')
    for r in rows:
        need(r['id']==f"span{r['span_ms']}_{r['initial_state_id']}_{r['variant']}" and r['span_ms'] in SPANS and
            r['initial_state_id'] in STATES and r['variant'] in METHODS and r['classification_evaluated'] is False,
            'row_factors_or_unperformed_classification')
        need(type(r['exact']) is bool and r['exact']==(r['state']=='Exact') and r['state'] in ('Exact','OutsideTolerance') and
            r['final_ticks'][3]==r['initial_ticks'][3]==40 and len(r['final_ticks'])==len(r['initial_ticks'])==4 and
            all(type(v) is int and v>=1 for v in r['final_ticks']),'actual_training_outcome_or_reference')
        if not r['plasticity_enabled'] or r['variant'].startswith('activity_'):
            need(r['initial_ticks']==r['final_ticks'],'unchanged_controls')
        need(math.isfinite(r['timing_interval_max_ms']) and r['timing_interval_max_ms']>=0 and
            math.isfinite(r['amplitude_error_max_percent']) and r['amplitude_error_max_percent']>=0,'finite_metrics')
        if r['variant']!='managed':
            need(r['learning_presentations']==120 and 0<=r['actual_delay_change_windows']<=120 and
                0<=r['proposed_nonzero_update_windows']<=120 and len(r['feedback_edges_per_path'])==4,'local_window_counts')
    return dict(conditions=50,exact=sum(r['exact'] for r in rows),outside_tolerance=sum(not r['exact'] for r in rows),
        actual_training_windows=sum(r['presentations'] for r in rows),classification_evaluated=False)


def collect(data,config,source):
    codec=load('p5_synthesis_codec',source/SCRIPTS/'Analyze-Server15CanonicalStudy.py')
    auditor=load('p5_synthesis_original_certificate',source/SCRIPTS/'Analyze-Server15LocalM4Study.py')
    local=load('p5_synthesis_original_near',source/SCRIPTS/'Analyze-Server15LocalTraining.py')
    summary_archive=Archive(data,config['training_summary']['pointer'],config['training_summary']['manifest_sha256'])
    summary=summary_archive.document('result.json')
    mechanism_archive=Archive(data,config['mechanism']['pointer'],config['mechanism']['manifest_sha256'])
    mechanism=mechanism_archive.document('analysis/result.json')
    need(summary['kind']=='axone_all_spans_local_m4_training_summary' and summary['analysis_complete'] is True and
        summary['calibration_and_test_executed'] is False and summary['scientific_conditions']==50 and
        mechanism['kind']=='axone_local_feedback_mechanism_analysis' and mechanism['analysis_complete'] is True and
        mechanism['condition_count']==40 and mechanism['classification_evaluated'] is False,'accepted_parent_scope')
    all_rows=summary['conditions'];need({r['id'] for r in all_rows}==identities() and len(all_rows)==50,'original_fifty_rows')
    mechs={r['id']:r for r in mechanism['conditions']}
    need(len(mechs)==40 and set(mechs)=={i for i in identities() if not i.endswith('_managed')},'original_forty_local_rows')
    parents=summary['parents'];need(len(parents)==5 and {p['span_ms'] for p in parents}==set(SPANS),'five_original_parents')
    accepted={r['id']:r for r in all_rows};rows=[];evidence=[];fixture=None
    for p in parents:
        pointer=read(member(data,p['analysis_pointer']))
        need(sha(member(data,p['analysis_pointer']).read_bytes())==p['analysis_pointer_sha256'],'original_reader_pointer_changed')
        analysis=Archive(data,p['analysis_pointer'],pointer['manifest']['sha256']);report=analysis.document('result.json')
        native=Archive(data,p['native_pointer'],p['native_manifest_sha256'],True)
        need(report['span_ms']==p['span_ms'] and report['analysis_complete'] is True and
            report['native_manifest_sha256']==p['native_manifest_sha256'] and report['native_cases']==11 and
            report['calibration_and_test_executed'] is False,'original_span_reader_scope')
        for row in report['conditions']:
            case=row['id'];need({k:v for k,v in row.items() if k!='details'}==accepted[case],'reader_and_summary_row_differ')
            prefix='native-gate/native/AxoneAllSpansLocalM4/'+case+'/'
            study=native.document(prefix+'study.json');roster={v['path']:v for v in study['artifacts']}
            need(len(roster)==len(study['artifacts']) and study['training_state']==row['state'] and
                study['training_complete']==row['exact'] and len(study['index'])==row['presentations'],'original_study_scope')
            def payload(record):
                need(roster.get(record['path'])==record,'selected_artifact_absent_from_study')
                native.bytes(prefix+record['path'])
                return codec.payload(native.folder/prefix,record)
            def artifact(name):
                record=roster.get(name,roster.get(name+'.zlib'));need(record is not None,'required_artifact');return payload(record)
            condition=json.loads(artifact('condition.json'));training_raw=artifact('training.json');training=json.loads(training_raw)
            need(condition['id']==case and condition['frequency_hz']==20000 and condition['M']==4 and
                condition['tolerances']==dict(amplitude_absolute=0.,amplitude_relative=.01,sync_s=.0001) and
                training['source_isi_s']==condition['source_isi_s'] and training['state']==row['state'],'actual_condition_and_training')
            captures=[];metadata_refs=[]
            for entry in study['index'][:4]+study['index'][-4:]:
                m=json.loads(payload(entry['evidence']));packet=m['evidence'];o=packet['observation'];prepared=packet['prepared']
                need(m['capture_complete'] is True and m['packet_preserved'] is True and o['complete'] is True and
                    o['specification']['pattern_hash']==canonical(condition['source_isi_s']) and
                    canonical(m['identity'])==prepared['base_model_revision']==prepared['effective_model_revision']==packet['current_base_revision'],
                    'selected_original_metadata_context')
                captures.append(dict(purpose=m['purpose'],input=m['input_index'],valid=o['valid'],revision=canonical(m['identity']),
                    epoch=prepared['model_epoch'],observation=o,trial_id=o['specification']['trial_id']))
                metadata_refs.append(dict(path=prefix+entry['evidence']['path'],raw_sha256=entry['evidence']['raw_sha256']))
            need(len({c['trial_id'] for c in captures})==8 and all(c['purpose']=='FinalVerification' and c['input']==i
                for i,c in enumerate(captures[-4:])),'fresh_final_four_input_set')
            need(all(c['purpose']=='CapturingReferences' and c['input']==i for i,c in enumerate(captures[:4])),
                'original_ordered_four_reference_windows')
            if fixture is None:
                fixture=dict(case_id=case,captures=[{'observation':{k:c['observation'][k] for k in
                    ('valid','complete','sample_count','peaks','stimuli')}} for c in captures])
            exact=auditor.certificate(training,captures,local);need(exact==row['exact'],'original_certificate_disagrees')
            value={k:v for k,v in row.items() if k!='details'};value.update(metrics(captures[:4],captures[-4:]))
            need(value['source_front_ticks']==condition['expected_source_ticks'],'actual_source_fronts_disagree')
            value.update(variant=case.split('_',2)[2],classification_evaluated=False,training_report_sha256=sha(training_raw),
                original_certificate_rechecked=True,selected_metadata=metadata_refs)
            if case in mechs:
                m=mechs[case];need(m['training_report_sha256']==sha(training_raw) and m['initial_ticks']==row['initial_ticks'] and
                    m['final_ticks']==row['final_ticks'] and m['state']==row['state'],'event_analysis_parent_differs')
                value.update({k:m[k] for k in ('learning_presentations','proposed_nonzero_update_windows','actual_delay_change_windows',
                    'clipped_path_occurrences','three_path_update_symmetry_preserved')})
                value['feedback_edges_per_path']=[v['feedback_edges'] for v in m['paths']]
            rows.append(value)
        evidence.extend([analysis.close(),native.close()])
    evidence.extend([summary_archive.close(),mechanism_archive.close()]);counts=validate_rows(rows)
    need(counts['actual_training_windows']==summary['actual_training_windows'] and counts['exact']==sum(r['exact'] for r in all_rows),
        'whole_training_summary_disagrees')
    return dict(rows=sorted(rows,key=lambda r:(r['span_ms'],r['initial_state_id'],r['variant'])),counts=counts,parents=evidence,metric_fixture=fixture,
        metadata_windows_read=400,raw_waveform_samples_reaudited=0,local_event_decompositions_recomputed=False,
        models_executed=False,classification_evaluated=False,inferential_statistics_performed=False)

"""Offline gallery for one closed Cal or locked Test source, on Elder only."""
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

BASE = Path('/home/user/dendr-timelearner2')
REGISTRY = Path('/home/user/timelearner-refactor')
SDK = Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Work/sdk/short20k-sdk-20261212-a1')
PRIMARY = Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
REPLICA = Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Data')
BRIDGE = 'short20k-evaluation-archive-bridge-20261212-a3'
PROOFS = PRIMARY/'runs'/'short20k-evaluation-archive-bridge-20261212-a2'
PHASES = {'characterisation':'Измерение максимумов', 'candidate':'Проверка порога',
          'confirmation':'Подтверждение порога', 'Test':'Независимая проверка',
          'Historical':'Историческая восьмёрка', 'ColdTarget':'Повтор после импорта'}


def write(path, value):
    with path.open('x', encoding='utf8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False, ensure_ascii=False)
        stream.write('\n')


def render(obs, phase, threshold, title, outcome, destination, pdf):
    import matplotlib.pyplot as plt
    import numpy as np
    origin = obs['begin']
    times = (np.array([s['time'] for s in obs['samples']])-origin)*1000
    events = (np.array(obs['stimulus_times'])-origin)*1000
    spikes = (np.array(obs['spike_times'])-origin)*1000
    soma = np.array([s['soma'] for s in obs['samples']])
    lt = np.array([s['lt_potential'] for s in obs['samples']])
    assert np.isfinite(soma).all() and np.isfinite(lt).all() and len(events) == 4
    fig, axes = plt.subplots(3, 2, figsize=(11.69, 8.27), sharex='col',
                             gridspec_kw={'height_ratios':[1, 2, 2.2]})
    try:
        diagnostic = phase == 'characterisation'
        if diagnostic:
            assert threshold == 100 and not len(spikes)
        details = 'Цель' if obs['label']=='target' else 'Отрицательный паттерн'
        verdict = 'без классификации' if diagnostic else outcome
        fig.suptitle(f"{title}   •   {PHASES[phase]}\n{obs['sample_id']}   •   {details}   •   {verdict}",
                     fontsize=15, y=.96)
        for col, right in enumerate((1500, min(1500, max(60, events[-1]+50)))):
            inputs, body, zone = axes[:, col]
            inputs.set_title('Полное окно' if not col else 'Начальный участок ответа')
            inputs.set_yticks([1, 2, 3, 4])
            inputs.set_ylim(.5, 4.5)
            for i, t in enumerate(events, 1):
                inputs.vlines(t, i-.34, i+.34, lw=2, color='#153e59')
            for i, channel in enumerate(soma.T, 1):
                body.plot(times, channel, label=str(i), lw=1.2)
            zone.plot(times, lt, color='#145e94', lw=1.3)
            if not diagnostic:
                zone.axhline(threshold, color='#bf4b06', ls='--', lw=1.3)
            for t in spikes:
                zone.axvline(t, color='#00855f', ls=':', lw=1.8)
            for ax in axes[:,col]:
                ax.grid(alpha=.22)
                ax.set_xlim(0, right)
                ax.ticklabel_format(axis='y', style='sci', scilimits=(-3, 3), useMathText=True)
            zone.set_xlabel('Время от начала окна, мс')
        axes[0,0].set_ylabel('Номер входа')
        axes[1,0].set_ylabel('Потенциал сомы')
        axes[2,0].set_ylabel('Потенциал\nнизкопороговой зоны')
        handles, labels = axes[1,0].get_legend_handles_labels()
        fig.legend(handles, ['Сома '+s for s in labels], loc='lower center', ncol=len(labels),
                   frameon=False, bbox_to_anchor=(.5, .078))
        note = ('Измерительный порог 100 за пределами шкалы. Спайков нет.' if diagnostic else
                f'Порог {threshold:.9g} показан штриховой линией. Спайки обозначены точечными линиями ({len(spikes)}).')
        fig.text(.5, .052, note, ha='center', fontsize=11)
        fig.text(.5, .023, 'Шаг 0,05 мс. Сброс перед каждым паттерном. Масштаб потенциалов индивидуален.',
                 ha='center', fontsize=10)
        fig.subplots_adjust(left=.117, right=.97, top=.814, bottom=.205, hspace=.36, wspace=.25)
        fig.savefig(destination, dpi=120)
        pdf.savefig(fig)
        return dict(events_ms=events.tolist(), spikes_ms=spikes.tolist(), sample_count=len(times),
                    soma_channels=soma.shape[1], lt_peak=float(max(lt)), threshold=threshold)
    finally:
        plt.close(fig)


def build(source, job, output, bundle, beat):
    from Scripts.StructTrain.TimeLearner.native_evidence import load, after
    from Scripts.StructTrain.TimeLearner.recording_observations import load_recorded_observation
    from Scripts.StructTrain.TimeLearner.artifact_context import artifact_scope
    from Scripts.StructTrain.TimeLearner.dendr_evaluation import PHASES as sizes, threshold_from_peaks
    from matplotlib.backends.backend_pdf import PdfPages

    def checked(path):
        data = path.read_bytes()
        record = dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        assert bundle['members'][job+'/'+path.relative_to(source).as_posix()] == record
        return record

    checked(source/'result.json')
    result = load(source/'result.json')
    assert result['execution']=='completed' and result['validity']=='valid'
    checked(source/'terminal.json')
    terminal = load(source/'terminal.json')
    assert terminal['case']==result and terminal['source_unchanged']
    is_cal = '-cal-' in job
    topology = 'classic-rs' if '-classic-' in job else 'branch-ns'
    assert result['condition_id']==f'short20k-ref-{topology}-c25pf-d25'
    assert result['variant'].lower()==job.split('-')[3]
    if is_cal:
        phases = ['characterisation']
        if result['physical_windows']==51:
            phases.extend(('candidate', 'confirmation'))
        checked(source/'threshold-proposal.json')
        proposal = load(source/'threshold-proposal.json')
    else:
        phases = ['Test','Historical','ColdTarget']
        lock = PRIMARY/'runs/short20k-study-control-20261212-a1/preTest-lock.json'
        assert hashlib.sha256(lock.read_bytes()).hexdigest() == result['lock_sha256']
        admission, = (a for a in load(lock)['Test_admissions'] if a['job']==job)
        assert admission['threshold']==result['threshold'] and admission['model_revision']==result['frozen_model_revision']
    assert sum(sizes[p] for p in phases)==result['physical_windows']
    method = 'Classic/Rs' if '-classic-' in job else 'Branch/Ns'
    title = f"{method}   •   {result['variant']}   •   25 пФ, 25 мс, 20000 Гц"
    rows, peaks = [], []
    with PdfPages(output/'gallery.pdf') as pdf:
        for phase in phases:
            folder = source/phase
            native = folder/'native'
            for path in (folder/'independent-evaluation.json', folder/'source-model.json', native/'evaluation.json'):
                checked(path)
            audit = load(folder/'independent-evaluation.json')
            model = load(folder/'source-model.json')
            threshold = model['neuron']['metadata']['calibration']['threshold']
            spec = load(native/'evaluation.json')
            assert spec['model_revision']==model['model_revision'] and len(spec['trials'])==sizes[phase]
            assert audit['full_primary_checked'] and audit['physical_windows']==sizes[phase]
            if phase!='ColdTarget':
                assert audit['metrics']['effective_threshold']==threshold
                verdicts = {v['trial_id']:v['classification'] for v in audit['metrics']['trials']}
            if phase in ('candidate','confirmation'):
                assert threshold==proposal['threshold'] and model['sha256']==result['selected_model_sha256']
            if not is_cal:
                assert model['sha256']==admission['model_sha256'] and threshold==result['threshold']
            with artifact_scope(native):
                for i, trial in enumerate(spec['trials']):
                    beat()
                    assert trial['observation']==f'trial-{i}.json' and trial['presentation_index']==i
                    path = native/trial['observation']
                    record = checked(path)
                    obs = load_recorded_observation(path, request_duration=1.5)
                    assert obs['valid'] and obs['complete'] and not obs['censored']
                    assert obs['model_before']==obs['model_after']==model['model_revision']
                    assert obs['frequency_hz']==20000 and obs['reset_policy']=='reset_per_trial'
                    assert len(obs['samples'])==30001 and all(abs(s['time']-obs['begin']-k/20000)<1e-7
                                                              for k,s in enumerate(obs['samples']))
                    assert all(obs[k]==trial[k] for k in ('sample_id','label','trial_id'))
                    last = obs['stimulus_times'][-1]
                    hits = [t for t in obs['spike_times'] if not after(last,t)]
                    target = obs['label']=='target'
                    outcome = ('TP' if hits else 'FN') if target else ('FP' if obs['spike_times'] else 'TN')
                    assert outcome==(audit['classification'] if phase=='ColdTarget' else verdicts[obs['trial_id']])
                    if phase=='characterisation':
                        peak = dict(sample_id=obs['sample_id'],label=obs['label'],
                                    whole_maximum=max(s['lt_potential'] for s in obs['samples']))
                        if target:
                            peak.update(early_maximum=max(s['lt_potential'] for s in obs['samples'] if after(last,s['time'])),
                                        post_last_maximum=max(s['lt_potential'] for s in obs['samples'] if not after(last,s['time'])))
                        peaks.append(peak)
                    png = output/f'{len(rows)+1:03}-{phase}-{i:03}.png'
                    info = render(obs, phase, threshold, title, outcome, png, pdf)
                    rows.append(dict(page=len(rows)+1, file=png.name, phase=phase, trial_id=obs['trial_id'],
                                     source=record, classification=None if phase=='characterisation' else outcome, **info))
    assert len(rows)==result['physical_windows'] and len(set(r['trial_id'] for r in rows))==len(rows)
    if is_cal:
        assert (proposal['status']=='candidate')==(len(phases)==3)
        assert peaks==proposal['rows'] and all(proposal[k]==v for k,v in threshold_from_peaks(peaks).items())
    return dict(job=job, rows=rows, proposal=proposal if is_cal else None, Native_calls=0,
                new_model_windows=0, visually_reviewed=False)


def main(job, attempt):
    assert re.fullmatch(r'short20k-(cal|test)-(classic|branch)-(f|f1|f5)-20261212-a1', job)
    assert re.fullmatch(r'a[1-9][0-9]?', attempt) and not sys.flags.optimize
    proof_path = PROOFS/(job+'.json')
    receipt = json.loads(proof_path.read_bytes())
    assert receipt['request_id']==job and receipt['source_jobs']==[job] and receipt['replica_verified']
    assert receipt['resource_closure_verified'] and receipt['source_namespace_unchanged']
    source = BASE/'archive-restores'/BRIDGE/job/job
    package = source.parent.with_name(job+'-package')
    assert str(package)==receipt['publication']['package_materialized']
    assert (source/'result.json').is_file() and (source/'terminal.json').is_file()
    gallery = job.replace('short20k-', 'short20k-gallery-').removesuffix('-a1')+'-'+attempt
    out = BASE/'readbacks'/gallery
    pub = PRIMARY/'runs'/gallery
    dest = REPLICA/'runs'/gallery
    assert not any(p.exists() for p in (out,pub,dest))
    sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations, ReservationError
    from Scripts.StructTrain.TimeLearner.external_archive import store
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext, replicate
    registry = Reservations.open_existing(REGISTRY/'resource-reservations.sqlite3')
    volume = Reservations.open_existing(REGISTRY/'resource-reservations-disk2tb.sqlite3')
    study = '5cbbc5fc-e234-404b-939b-62ee332464f2'
    primary = ArchiveContext(PRIMARY,'dendr-timelearner2',study,'96685a22-e756-46c2-aa94-0072ba026f60','primary')
    replica = ArchiveContext(REPLICA,'dendr-timelearner2',study,'bdce05f4-ffe2-467a-a71d-0748dc269d40','replica')
    primary.checked()
    replica.checked()
    reads = [source,package,SDK,proof_path.parent,Path(__file__).resolve().parent]
    if '-test-' in job:
        reads.append(PRIMARY/'runs/short20k-study-control-20261212-a1')
    resources = [dict(path=str(p), access='read') for p in reads]+[dict(path=str(out),access='write')]
    gib = 1024**3
    claim = registry.reserve('dtl2-'+gallery, resources, ttl_seconds=1800,
                             demands=dict(memory_bytes=4*gib, disk_bytes=2*gib,slots=1))
    disk = None
    deadline = time.monotonic()+3600
    last = 0

    def beat():
        nonlocal last
        assert time.monotonic()<deadline
        if time.monotonic()-last > 15:
            registry.heartbeat(claim['token'],ttl_seconds=1800)
            if disk:
                volume.heartbeat(disk['token'],ttl_seconds=1800)
            last = time.monotonic()

    def release(owner, reservation):
        for i in range(31):
            try:
                owner.release(reservation['token'],note='Offline closed gallery, no new model windows')
                return
            except sqlite3.OperationalError as error:
                if i==30 or 'locked' not in str(error):
                    raise
                time.sleep(2)

    try:
        out.mkdir()
        write(out/'reservation.json',claim)
        os.environ['MPLCONFIGDIR'] = str(out/'matplotlib')
        import matplotlib
        matplotlib.use('Agg')
        matplotlib.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'path.simplify':False})
        bundle_data = (package/'bundle/bundle.json').read_bytes()
        assert hashlib.sha256(bundle_data).hexdigest()==receipt['publication']['references']['bundle/bundle.json']['sha256']
        figures = out/'figures'
        figures.mkdir()
        result = build(source,job,figures,json.loads(bundle_data),beat)
        previews = out/'pages'
        previews.mkdir()
        subprocess.run(['pdftoppm','-png','-scale-to','830',figures/'gallery.pdf',previews/'page'],
                       check=True, timeout=600)
        assert len(list(previews.glob('page-*.png'))) == len(result['rows'])
        result['source_proof_sha256'] = hashlib.sha256(proof_path.read_bytes()).hexdigest()
        write(figures/'index.json',result)
        files = sorted(figures.iterdir())+[Path(__file__).resolve()]
        assert sum(p.stat().st_size for p in files) < gib//2
        admission = min(deadline,time.monotonic()+600)
        while not disk:
            beat()
            assert time.monotonic()<admission
            try:
                disk = volume.reserve('dtl2-'+gallery,[dict(path=str(p),access='write') for p in
                    (PRIMARY/'objects',pub)],ttl_seconds=1800,demands=dict(disk_bytes=gib))
            except ReservationError as error:
                if str(error) not in ('reservation_capacity_exhausted','reservation_resource_conflict'):
                    raise
                time.sleep(3)
            except sqlite3.OperationalError as error:
                if 'locked' not in str(error):
                    raise
                time.sleep(3)
        write(out/'primary-reservation.json',disk)
        assert shutil.disk_usage(REPLICA).free>161*gib and shutil.disk_usage(PRIMARY).free>65*gib
        pub.mkdir()
        dest.mkdir()
        review = pub/'review-PNG'
        review.mkdir()
        for path in files:
            beat()
            reference = store(path, primary)
            replicate(reference, primary, replica)
            for root in (pub,dest):
                write(root/(path.name+'.archive.json'),reference)
            if path.suffix=='.png' or path.name in ('gallery.pdf','index.json'):
                copy = (review if path.suffix=='.png' else pub)/path.name
                shutil.copyfile(path,copy)
                assert hashlib.sha256(copy.read_bytes()).hexdigest()==reference['sha256']
        (pub/'pages').mkdir()
        for preview in previews.glob('page-*.png'):
            beat()
            target=pub/'pages'/preview.name
            shutil.copyfile(preview,target)
            assert target.read_bytes()==preview.read_bytes()
        terminal = dict(job=gallery, source=job, patterns=len(result['rows']), replica_verified=True,
                        Native_calls=0, new_model_windows=0, visual_review_complete=False)
        write(out/'terminal.json',terminal)
    finally:
        try:
            if disk:
                release(volume,disk)
        finally:
            release(registry,claim)
    print(json.dumps(terminal))


if __name__ == '__main__':
    main(*sys.argv[1:])

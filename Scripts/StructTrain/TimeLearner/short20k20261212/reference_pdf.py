"""Bind a complete, closed set of 24 UTF-8 figures, publish and render a review PDF."""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

assert not sys.flags.optimize
sys.dont_write_bytecode=True
B=Path('/home/user/dendr-timelearner2')
H=Path('/home/user/timelearner-refactor')
S=Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Work/sdk/short20k-sdk-20261212-a1')
P=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
R=Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Data')
C=Path(__file__).parent
q=json.loads((C/'request.json').read_bytes())
J=q['job_id']
assert C==B/'controls'/J and hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
source=q['source_job']
assert source=='short20k-all-reference-analysis-20261212-a2'
A=B/'readbacks'/source
O=B/'readbacks'/J
control=B/'controls'/source
sys.path.insert(0,str(S))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext,replicate

def write(path, value):
    with path.open('x') as stream:
        json.dump(value,stream,indent=2,allow_nan=False)
        stream.write('\n')

def run(*args):
    return subprocess.run(args,capture_output=True,check=True,timeout=120).stdout.decode()

def release(registry,claim):
    for i in range(31):
        try:
            registry.release(claim['token'],note='Closed reference PDF publication only')
            return
        except sqlite3.OperationalError as error:
            if 'locked' not in str(error) or i==30:
                raise
            time.sleep(2)

service='dendr-timelearner2-'+source+'.service'
handle=dict(line.split('=',1) for line in run('systemctl','--user','show',service,'-p','MainPID','-p','ActiveState','-p','Result').splitlines())
assert handle['MainPID']=='0' and handle['ActiveState'] in ('inactive','failed')
with sqlite3.connect((H/'resource-reservations.sqlite3').as_uri()+'?mode=ro',uri=True) as db:
    assert db.execute('select state from leases where job_id=?',('dtl2-'+source,)).fetchall()==[('released',)]
main=Reservations.open_existing(H/'resource-reservations.sqlite3')
volume=Reservations.open_existing(H/'resource-reservations-disk2tb.sqlite3')
primary=ArchiveContext(P,'dendr-timelearner2','5cbbc5fc-e234-404b-939b-62ee332464f2','96685a22-e756-46c2-aa94-0072ba026f60','primary')
replica=ArchiveContext(R,'dendr-timelearner2','5cbbc5fc-e234-404b-939b-62ee332464f2','bdce05f4-ffe2-467a-a71d-0748dc269d40','replica')
primary.checked()
replica.checked()
G=1024**3
paths=[dict(path=str(p),access='read') for p in (C,A,control,S)]
lease=main.reserve('dtl2-'+J,paths+[dict(path=str(O),access='write')],ttl_seconds=1800,
                   demands=dict(memory_bytes=4*G,disk_bytes=2*G,slots=1))
disk=None
try:
    O.mkdir()
    write(O/'main.json',lease)
    worker=control/'worker.py'
    assert hashlib.sha256(worker.read_bytes()).hexdigest()==q['source_sha256']
    before=(A/'result.json').read_bytes()
    result=json.loads(before)
    assert result['execution']=='completed' and result['validity']=='valid' and result['Native_calls']==0
    cases={v['case_id']:v for v in result['cases']}
    assert len(cases)==len(result['cases'])==24 and set(cases)==set(q['case_ids'])
    source_files=[A/'result.json',worker]
    pdfs=[]
    for ident in q['case_ids']:
        row=cases[ident]
        assert row['peaks'][0]['role']=='Полная пачка' and len(row['curve_sha256'])==10
        assert row['six_omission_traces_and_geometry_independently_recomputed']
        assert row['four_single_positions_and_complete_windows_checked']
        svg,png,pdf=[A/'figures'/(ident+'.'+ext) for ext in ('svg','png','pdf')]
        assert 'Одиночные импульсы' in svg.read_text(encoding='utf8')
        assert png.read_bytes().startswith(b'\x89PNG') and pdf.read_bytes().startswith(b'%PDF')
        source_files.extend((svg,png,pdf))
        pdfs.append(pdf)
    assert len(list((A/'figures').iterdir()))==72
    pdf=O/'references.pdf'
    run('pdfunite',*pdfs,pdf)
    assert any(line.startswith('Pages:') and line.split()[-1]=='24' for line in run('pdfinfo',pdf).splitlines())
    review=O/'review'
    review.mkdir()
    run('pdftoppm','-png','-scale-to','860',pdf,review/'page')
    previews=sorted(review.glob('page-*.png'))
    assert len(previews)==24
    files=source_files+[pdf,Path(__file__)]
    assert sum(p.stat().st_size for p in files)<700*1024**2
    assert shutil.disk_usage(P).free>66*G and shutil.disk_usage(R).free>162*G
    stop=time.monotonic()+600
    while disk is None:
        assert time.monotonic()<stop
        try:
            disk=volume.reserve('dtl2-'+J,[dict(path=str(p),access='write') for p in (P/'objects',P/'runs'/J)],
                                ttl_seconds=1800,demands=dict(disk_bytes=2*G))
        except ReservationError as exc:
            if str(exc) not in ('reservation_capacity_exhausted','reservation_resource_conflict'):
                raise
            time.sleep(2)
        except sqlite3.OperationalError as exc:
            if 'locked' not in str(exc):
                raise
            time.sleep(2)
    write(O/'volume.json',disk)
    pub=P/'runs'/J
    dest=R/'runs'/J
    pub.mkdir()
    dest.mkdir()
    (pub/'review-PNG').mkdir()
    for path in files:
        main.heartbeat(lease['token'],ttl_seconds=1800)
        volume.heartbeat(disk['token'],ttl_seconds=1800)
        ref=store(path,primary)
        assert replicate(ref,primary,replica)['all_destinations_verified']
        name='source-worker.py' if path==worker else path.name
        for folder in (pub,dest):
            write(folder/(name+'.archive.json'),ref)
        if path==pdf:
            shutil.copyfile(pdf,pub/pdf.name)
            assert hashlib.sha256((pub/pdf.name).read_bytes()).hexdigest()==ref['sha256']
    for path in previews:
        target=pub/'review-PNG'/path.name
        shutil.copyfile(path,target)
        assert path.read_bytes()==target.read_bytes()
    assert before==(A/'result.json').read_bytes()
    receipt=dict(source_handle=handle,execution='completed',source_job=source,publication=J,
                 source_bytes=sum(p.stat().st_size for p in source_files),replica_verified=True,
                 pages=q['case_ids'],Native_calls=0,new_scientific_windows=0,visual_review_complete=False)
    write(O/'terminal.json',receipt)
finally:
    try:
        if disk:
            release(volume,disk)
    finally:
        release(main,lease)

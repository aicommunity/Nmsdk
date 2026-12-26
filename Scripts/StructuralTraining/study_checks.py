"""Run the real scenario in a disposable configuration tree. Requires probe.py BUILD --scenarios."""
import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from catalog_inventory import bin_dir
import hashlib

parser = argparse.ArgumentParser()
parser.add_argument('build', type=Path)
parser.add_argument('label')
parser.add_argument('jobs', nargs='*')
parser.add_argument('--workers', type=int, default=2)
parser.add_argument('--platform', default='offscreen')
parser.add_argument('--guide',action='store_true',help='Capture high resolution guide images at double density')
args=parser.parse_args()
build=args.build.resolve()
runtime=build/'runtime/Release'
out=build/args.label
configs=bin_dir/'Configs'
catalogue='StructuralTraining/Catalog'
cards=json.loads((configs/catalogue/'catalog.json').read_bytes())['projects']
qt=Path(os.environ.get('QT_ROOT','C:/Qt/5.15.2/msvc2019_64'))
windows=sys.platform=='win32'
matrix=[
    (1366,725,1.,'ru',False,False,False,'epoch-51-61'),
    (1920,1016,1.5,'ru',False,True,False,'epoch-51-61'),
    (1600,900,1.25,'en',True,False,False,'MC03Learner'),
    (1920,1016,1.75,'ru',True,True,False,'Equal-22-B'),
    (1920,1080,2.,'en',False,True,False,'epoch-51-61'),
    (820,610,1.,'ru',False,True,True,'Learner'),
    (1366,725,1.,'ru',True,False,False,'RC-22-5'),
    (1920,1016,1.5,'en',False,False,False,'SpikeTrainer'),
    (1366,725,1.,'ru',False,False,False,'replay-mean'),
    (1920,1016,1.5,'ru',False,True,False,'replay-stage-06'),
    (1366,725,1.,'ru',False,False,False,'replay-2022-mean'),
    (1920,1016,1.5,'ru',False,True,False,'replay-lag-06'),
    (1366,725,1.,'ru',False,False,False,'Iris2022'),
    (1920,1016,1.5,'ru',False,True,False,'IrisMean2022'),
    (1600,900,1.25,'en',True,False,False,'IrisOrder')]
keys={'epoch-full':'epoch-51-61','boundary':'epoch-51-61','workspace':'Learner','workspace-en':'Learner','eremenko-mean':'IrisMean2022','eremenko-switch':'Iris2022',
      'eremenko-step':'Iris2022','eremenko-full':'Iris2022','train':'Learner','mean':'iris-mean','steps':'epoch-51-61','check':'Equal-22-B','changed':'Equal-22-B','pca':'PCAReplay','network':'MC01Learner',
      'network-spike':'SpikeLearner','network-spike-trainer':'SpikeTrainer'}


def copy_assets(folder, job, key, shard=None):
    shutil.copytree(configs/catalogue,folder/catalogue)
    for idx, card in enumerate(cards):
        if job=='all':
            pass
        elif job=='state-audit':
            if card['name'] not in {'Legacy-XOR','MC01Learner','Equal-22-B','Equal-22-C',
                'iris-mean','epoch-51-61','Iris2022','IrisMean2022','pair-2','Audit-22-C',
                'Audit-22-B','Learner','Legacy-SpikeTrainer','Trainer','PCAReplay',
                'Legacy-SpikeAnsTrainer','SpikeLearner'}:
                continue
        elif shard is not None:
            w, n = shard
            if idx % n != w:
                continue
        elif card['name'] not in {key,'epoch-51-61','Learner','MC03Learner'}:
            continue
        rel=Path(card['path']).parent
        (folder/rel).mkdir(parents=True,exist_ok=True)
        for name in card['files']:
            shutil.copyfile(configs/rel/name,folder/rel/name)


def run(job):
    visual=job.startswith('v')
    mode='steps' if job=='steps-en' else job
    width,height,scale,lang,dark,compact,large,key=matrix[int(job[1:]) if visual else 0]
    if job=='workspace-en':
        width,height,scale,lang,dark,compact=1920,1080,1.5,'en',True,True
    if args.guide:
        width,height,scale=2732,1450,2.
        if job in ('workspace-en','v2','v4','steps-en'):
            width,height,lang,dark,compact=2560,1440,'en',True,True
    shard=None
    if job.startswith('sweep-'):
        _, w_str, n_str = job.split('-')
        shard = (int(w_str), int(n_str))
        mode = 'sweep'
    panel=job.startswith(("Equal-","Mixed-","RC-","trainer-"))
    key=job if panel or job.startswith(('Legacy-','replay-')) else keys.get(mode,key)
    path=out/job
    path.mkdir(parents=True)
    copy_assets(path,job,key,shard=shard)
    env=dict(os.environ,SC_MODE='studies',SC_DIR=str(path),SC_COUNT='3',STUDY_JOB='visual' if visual else 'panel' if panel else mode,
             STUDY_WIDTH=str(width),STUDY_HEIGHT=str(height),STUDY_KEY=key,STUDY_ID='-'+args.label+'-'+job,
             QT_QPA_PLATFORM=args.platform,QT_SCALE_FACTOR=str(scale),NMSDK_TRAINING_LANGUAGE=lang)
    if shard is not None:
        env['SWEEP_WORKER']=str(shard[0])
        env['SWEEP_WORKERS']=str(shard[1])
    if windows:
        env.update(PATH=os.pathsep.join([str(qt/'bin'),str(bin_dir/'Platform/Win'),env['PATH']]),
                   QT_PLUGIN_PATH=str(qt/'plugins'),QT_QPA_FONTDIR='C:/Windows/Fonts')
    if args.guide and windows and args.platform=='offscreen':
        # The offscreen plugin otherwise picks the first installed Latin display
        # typeface and a different fallback for Cyrillic. Use the Windows UI family.
        fonts=path/'test-fonts'
        fonts.mkdir()
        for font in ['segoeui','segoeuib','segoeuii','segoeuiz','seguisym','consola']:
            src=Path(os.environ['WINDIR'])/'Fonts'/(font+'.ttf')
            if src.is_file():shutil.copyfile(src,fonts/src.name)
        if (fonts/'segoeui.ttf').is_file():env['QT_QPA_FONTDIR']=str(fonts)
    env['STUDY_MANUAL']=str(bin_dir/'Help')
    if job in ('v6','v7'):env['STUDY_AUTO']='1'
    if large:env['STUDY_FONT']='1'
    if dark:env['PANEL_DARK']='1'
    if compact:env['STUDY_COMPACT']='1'
    start=time.monotonic()
    with (path/'process.log').open('wb') as log:
        try:
            rc=subprocess.run([runtime/os.environ.get('STUDY_DRIVER','ScenarioProbe.exe' if windows else 'ScenarioProbe'),'--scenario','structural-training'],
                              cwd=runtime,env=env,stdout=log,stderr=subprocess.STDOUT,
                              timeout=260 if visual else 22000 if job in ('epoch-full','eremenko-full') else 3600).returncode
        except subprocess.TimeoutExpired:rc=-1
    events=(path/'events.txt').read_text(encoding='utf-8').splitlines() if (path/'events.txt').exists() else []
    issues=[x for x in events if x.startswith(('FAIL','CLIP','message '))]
    if not events or events[-1]!='PASS' or rc:issues.append(str(events[-5:]))
    if job=='all' or shard is not None:
        for idx, card in enumerate(cards):
            if shard is not None and idx % shard[1] != shard[0]:
                continue
            for name,expected in card['files'].items():
                f=path/Path(card['path']).parent/name
                if hashlib.sha256(f.read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=expected:
                    issues.append('source modified '+str(f))
    result=dict(job=job,code=rc,elapsed=round(time.monotonic()-start,1),opened=sum(x.startswith('open ') for x in events),
                screen=[width,height,scale,lang,dark,'auto' if 'STUDY_AUTO' in env else 'compact' if compact else 'normal',large],issues=issues[:24])
    print(json.dumps(result,ensure_ascii=True),flush=True)
    (path/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return not issues


jobs=args.jobs or ['v'+str(i) for i in range(len(matrix))]+['all','train','check','steps','paper','Legacy-SpikeTrainer','Legacy-XOR']
with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
    results=list(pool.map(run,jobs))
sys.exit(int(not all(results)))

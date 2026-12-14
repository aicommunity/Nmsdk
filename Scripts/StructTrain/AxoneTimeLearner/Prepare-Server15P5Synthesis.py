"""Read retained P5 metadata, test its synthesis, render figures; no model."""
import argparse
import ast
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import traceback

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CTL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
CONFIG='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/analysis/P5-synthesis-figures-v1.json'
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
CODE=[SCRIPTS+n for n in ['p5_synthesis.py','test_p5_synthesis.py','Plot-Server15P5Synthesis.py',
    'Prepare-Server15P5Synthesis.py','Analyze-Server15CanonicalStudy.py','Analyze-Server15LocalM4Study.py',
    'Analyze-Server15LocalTraining.py','Seal-Server15Attempt.py','windows_owned_worker.py']]
CODE+=['Scripts/StructTrain/TimeLearner/'+n for n in ['model_identity.py','native_evidence.py','windows_process.py','runtime.py']]
CODE+=['Docs/StructTrain/AxoneTimeLearner/P5SynthesisFiguresProtocol-20261203.ru.md',CONFIG]


def need(value,why):
    if not value:raise ValueError('p5_figure_preparation_'+why)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def git(repo,*args,payload=None):
    p=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],input=payload,capture_output=True,timeout=120)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-2000:]);return p.stdout


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and len(a.root_commit)==40 and all(c in '0123456789abcdef' for c in a.root_commit),'server_and_exact_root')
    out=a.output.resolve();need(out.parent==CTL and not out.exists(),'fresh_control_output');out.mkdir()
    result=dict(kind='axone_p5_synthesis_preparation',schema_version=1,analysis_complete=False,root_commit=a.root_commit,
        models_executed=False,cpp_compiled=False,classification_evaluated=False,raw_waveform_samples_reaudited=0,png_visual_qa_performed=False)
    try:
        import hashlib
        modules={m:git(ROOT,'ls-tree',a.root_commit,m).decode().split()[2] for m in ['Bin','Libraries/Nmsdk-PulseLib','Rdk']}
        source=out/'source';source.mkdir();groups={};records=[]
        names=set(CODE)|{n for n in git(ROOT,'ls-tree','-rz','--name-only',a.root_commit,
            'Scripts/StructTrain/TimeLearner').decode().split('\0') if n.endswith('.py')}
        for name in sorted(names):
            m=next((m for m in modules if name.startswith(m+'/')),'');groups.setdefault(m,[]).append(name)
        for m,rows in groups.items():
            head=modules[m] if m else a.root_commit
            raw=git(ROOT/m,'cat-file','--batch',payload=''.join(head+':'+(n[len(m)+1:] if m else n)+'\n' for n in rows).encode());offset=0
            for name in rows:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','source_blob')
                size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
                if name.endswith('.py'):ast.parse(payload,filename=name)
                records.append(dict(workspace_path=name,commit=head,bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest()))
            need(offset==len(raw),'complete_source_batch')
        need((source/SCRIPTS/Path(__file__).name).read_bytes()==Path(__file__).read_bytes(),'published_producer')
        before={r['workspace_path']:r['sha256'] for r in records};sys.path[:0]=[str(source),str(source/SCRIPTS)]
        core=load('p5_synthesis',source/SCRIPTS/'p5_synthesis.py');config=core.read(source/CONFIG)
        need(config['kind']=='axone_p5_synthesis_configuration' and config['schema_version']==1 and
            config['models_allowed'] is False and config['classification_evaluated'] is False and
            config['raw_waveform_samples_reaudited']==0 and config['expected_tests']==10 and
            config['expected_conditions']==50 and config['expected_local_conditions']==40 and config['spans_ms']==list(core.SPANS) and
            config['minimum_free_bytes']==64*1024**3 and config['maximum_figure_bytes']==256*1024**2,'published_analysis_scope')
        seal=load('p5_synthesis_archive',source/SCRIPTS/'Seal-Server15Attempt.py');seal.root_identity(DATA,core.ARCHIVE)
        need(shutil.disk_usage(DATA).free>=64*1024**3,'free_disk_before_read')
        data=core.collect(DATA,config,source);dataset=out/'dataset.json';dataset.write_bytes(core.encoded(data))
        os.environ['AXONE_P5_SYNTHESIS_TEST_DATA']=str(dataset)
        owned=load('p5_synthesis_owned',source/SCRIPTS/'windows_owned_worker.py')
        bootstrap=out/'run-tests.py';bootstrap.write_text('import sys,runpy\nsys.dont_write_bytecode=True\nsys.path[:0]='+
            repr([str(source),str(source/SCRIPTS)])+'\nrunpy.run_path('+repr(str(source/SCRIPTS/'test_p5_synthesis.py'))+',run_name="__main__")\n',encoding='utf-8')
        ast.parse(bootstrap.read_bytes())
        with owned.OwnedWorker(python=sys.executable,entry=bootstrap,arguments=['-v'],output=out/'test-owner',
                memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=600) as job:closed=job.wait()
        log=(out/'test-owner/stderr.log').read_bytes().replace(b'\r\n',b'\n')
        need(closed['returncode']==0 and closed['all_processes_closed'] and closed['validity']=='valid' and
            not closed['descendants_terminated'] and b'Ran 10 tests' in log and b'\nOK\n' in log and b'skipped' not in log.lower(),
            'ten_actual_corpus_tests')
        figures=DATA/'Experiments'/('p5-synthesis-'+a.root_commit[:8]+'-01')
        argv=['--dataset',str(dataset),'--dataset-sha256',core.sha(dataset.read_bytes()),'--site-packages',config['site_packages'],'--output',str(figures)]
        peak=0;stop=None
        with owned.OwnedWorker(python=sys.executable,entry=source/SCRIPTS/'Plot-Server15P5Synthesis.py',arguments=argv,
                output=out/'plot-owner',memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=1200) as job:
            while True:
                used=sum(f.stat().st_size for f in figures.rglob('*') if f.is_file()) if figures.exists() else 0;peak=max(peak,used)
                if used>=config['maximum_figure_bytes']-16*1024**2:stop='figure_retention_threshold'
                if shutil.disk_usage(DATA).free<64*1024**3:stop=stop or 'minimum_free_disk_bytes'
                plotted=job.cancel() if stop else job.poll()
                if plotted is not None:break
                time.sleep(.1)
        proof=core.read(figures/'result.json') if (figures/'result.json').is_file() else {}
        need(stop is None and plotted['returncode']==0 and plotted['all_processes_closed'] and plotted['validity']=='valid' and
            not plotted['descendants_terminated'] and proof.get('analysis_complete') is True,'closed_plot_render')
        need({Path(f['name']).stem for f in proof['files']}==set(config['figures']) and len(proof['files'])==6,'complete_declared_figure_set')
        need(all(core.sha((source/n).read_bytes())==digest for n,digest in before.items()),'immutable_source_export')
        compact={k:v for k,v in data.items() if k!='metric_fixture'};(out/'synthesis.json').write_bytes(core.encoded(compact))
        result.update(analysis_complete=True,module_commits=modules,source_records=records,source_files=len(records),
            python_AST_files=sum(r['workspace_path'].endswith('.py') for r in records),counts=data['counts'],unit_tests_passed=10,
            test_job=closed,plot_job=plotted,figure_output=str(figures),figure_result_sha256=core.sha((figures/'result.json').read_bytes()),
            dataset_sha256=core.sha(dataset.read_bytes()),peak_figure_bytes=peak,figure_stop_is_atomic_ceiling=False,
            selected_metadata_windows_read=400,full_raw_archive_reaudited=False)
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ['analysis_complete','counts','unit_tests_passed','figure_output','error']}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())

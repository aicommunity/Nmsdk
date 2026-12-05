"""Qualify full growth matrix and verified resume source and its real busy refusal; no models."""
import argparse
import ast
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import traceback

SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
PROTOCOL='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-growth-matrix-source-v1.json'
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    sys.dont_write_bytecode=True
    if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
    out=a.output.resolve()
    if out.parent!=CONTROL or out.exists():raise RuntimeError('fresh_source_output')
    out.mkdir();result=dict(kind='axone_trained_arbor_runtime_source_preparation',schema_version=1,
        analysis_complete=False,root_commit=a.root_commit,models_executed=False,cpp_compiled=False,
        actual_growth_runtime_admitted=False,actual_P5_readback_repeated=False,runtime_conditions_bound=0)
    try:
        # The exporter is itself the exact pinned Git blob, without local execution.
        import subprocess
        git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
        raw=subprocess.check_output([git,'-C',str(ROOT),'show',a.root_commit+':'+SCRIPTS+'Prepare-Server15P8ContractClosure.py'],timeout=60)
        exporter=out/'exporter.py';exporter.write_bytes(raw);q=load('growth_dispatch_exporter',exporter)
        q.need(q.re.fullmatch('[0-9a-f]{40}',a.root_commit),'exact_root')
        bin_head=q.git(ROOT,'ls-tree',a.root_commit,'Bin').decode().split()[2]
        protocol=json.loads(q.git(ROOT/'Bin','show',bin_head+':'+PROTOCOL[4:]))
        q.need(protocol['expected_unit_tests']==94 and protocol['models_allowed'] is False,'source_protocol')
        modules={m:q.git(ROOT,'ls-tree',a.root_commit,m).decode().split()[2] for m in ['Bin','Libraries/Nmsdk-PulseLib','Rdk']}
        names={PROTOCOL,'Docs/StructTrain/AxoneTimeLearner/TrainedArborGrowthDispatchProtocol-20261203.ru.md','Docs/StructTrain/AxoneTimeLearner/TrainedArborGrowthMatrixProtocol-20261203.ru.md'}
        names|={n for n in q.git(ROOT,'ls-tree','-rz','--name-only',a.root_commit,
            'Scripts/StructTrain/AxoneTimeLearner','Scripts/StructTrain/TimeLearner').decode().split('\0') if n.endswith('.py')}
        for n in q.COUNTS:
            name=q.PROTOCOLS+n;names.add(name)
            names|={r['workspace_path'] for r in json.loads(q.git(ROOT/'Bin','show',bin_head+':'+name[4:]))['source_records']}
        source=out/'source';source.mkdir();groups={};records=[]
        for name in sorted(names):
            m=next((m for m in modules if name.startswith(m+'/')),'')
            groups.setdefault(m,[]).append((name,name[len(m)+1:] if m else name))
        for m,rows in groups.items():
            head=modules[m] if m else a.root_commit
            data=q.git(ROOT/m,'cat-file','--batch',payload=''.join(head+':'+n+'\n' for _,n in rows).encode());offset=0
            for name,_ in rows:
                end=data.index(b'\n',offset);header=data[offset:end].split();q.need(len(header)==3 and header[1]==b'blob','source_blob')
                size=int(header[2]);payload=data[end+1:end+1+size];offset=end+size+2
                path=q.member(source,name);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
                if name.endswith('.py'):ast.parse(payload,filename=name)
                records.append(dict(workspace_path=name,commit=head,bytes=len(payload),sha256=q.sha(payload)))
            q.need(offset==len(data),'batch_complete')
        q.need((source/SCRIPTS/Path(__file__).name).read_bytes()==Path(__file__).read_bytes(),'published_producer')
        before=q.snapshot(source);sys.path[:0]=[str(source),str(source/SCRIPTS)]
        owned=load('growth_source_owned',source/SCRIPTS/'windows_owned_worker.py');tests=[]
        for name,count in protocol['unit_test_modules'].items():
            case_root=out/(Path(name).stem+'-files');case_root.mkdir()
            os.environ['AXONE_GROWTH_DISPATCH_TEST_ROOT']=str(case_root)
            os.environ['AXONE_ARBOR_DISPATCH_TEST_ROOT']=str(case_root)
            os.environ['AXONE_READER_SOURCE_ROOT']=str(source)
            bootstrap=out/('run-'+Path(name).stem+'.py')
            bootstrap.write_text('import sys,runpy\nsys.dont_write_bytecode=True\nsys.path[:0]='+
                repr([str(source),str(source/SCRIPTS)])+'\nrunpy.run_path('+repr(str(source/SCRIPTS/name))+',run_name="__main__")\n',encoding='utf-8')
            with owned.OwnedWorker(python=sys.executable,entry=bootstrap,arguments=['-v'],
                    output=out/(Path(name).stem+'-owner'),memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=600) as job:
                closed=job.wait()
            log=(out/(Path(name).stem+'-owner/stderr.log')).read_bytes().replace(b'\r\n',b'\n')
            q.need(closed['returncode']==0 and closed['all_processes_closed'] and closed['execution']=='completed' and
                closed['validity']=='valid' and not closed['descendants_terminated'] and ('Ran '+str(count)+' tests').encode() in log and
                b'\nOK\n' in log and b'skipped' not in log.lower(),'unit_tests_failed:'+name)
            tests.append(dict(module=name,tests=count,owned_result=closed,stderr_sha256=q.sha(log)))
        driver=load('growth_real_dispatch_probe',source/SCRIPTS/'run_arbor_growth_case.py')
        try:driver.require_idle()
        except ValueError as error:
            q.need(str(error)=='growth_dispatch_active_model_or_build','actual_compute_refusal')
            result['actual_active_model_or_build_refused']=True
        else:result['actual_active_model_or_build_refused']=False
        q.need(before==q.snapshot(source),'source_export_immutable')
        result.update(analysis_complete=True,module_commits=modules,unit_tests_passed=sum(v['tests'] for v in tests),
            tests=tests,source_records=records,source_files=len(records),python_AST_files=sum(v['workspace_path'].endswith('.py') for v in records))
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:result.get(k) for k in ['analysis_complete','unit_tests_passed','error']}));return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())

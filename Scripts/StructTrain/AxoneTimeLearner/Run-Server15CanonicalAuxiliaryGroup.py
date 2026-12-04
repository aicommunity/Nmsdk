"""Read one closed e050760b canonical group with the published auxiliary reader.

Every model already ran. Refuse existing analysis attempts instead of retrying
Train or hiding an earlier reader failure. Native and its protocol stay intact.
"""
import argparse
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback
from types import SimpleNamespace
import uuid

COMPILED='e050760b62cd60c53e6b5825ca2ebc2e5ec919af'
READER='d688257fca0318eb3bbd24e89ab970ab6ca73c9d'
REGISTRATION='5be6a28fc713972f427dbdb21b79d4e8279d1315'
LINEAGE='288a8c06b2e4b2a316dd6a831304d272f3c87920'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
SELF=SCRIPTS+'Run-Server15CanonicalAuxiliaryGroup.py'
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--producer-root-commit',required=True)
    p.add_argument('--group-ordinal',type=int,choices=(3,4),required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if socket.gethostname().upper()!='AQUA3060' or not re.fullmatch('[0-9a-f]{40}',a.producer_root_commit):
        raise RuntimeError('server15_and_exact_producer_required')
    source=Path(r'C:\Projects\nmsdk-axone-sdks')/COMPILED[:8]
    lineage_source=Path(r'C:\Projects\nmsdk-axone-sdks')/LINEAGE[:8]
    os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
    sys.path[:0]=[str(source),str(lineage_source/SCRIPTS)]
    import main_evaluation_lineage as h
    from Scripts.StructTrain.AxoneTimeLearner import main_native_group_state as native_group
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity,record
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    def published(commit,name):
        return subprocess.check_output([GIT,'-C',str(source),'show',commit+':'+name],creationflags=0x08000000)
    h.need(Path(__file__).read_bytes()==published(a.producer_root_commit,SELF),'auxiliary_group_unpublished_producer')
    h.need(Path(h.__file__).read_bytes()==published(LINEAGE,SCRIPTS+'main_evaluation_lineage.py'),
        'auxiliary_group_lineage_reader_changed')
    reader=CONTROL/'main-reader-producers-180-01/Analyze-Server15MainTraining.py'
    h.need(reader.read_bytes()==published(READER,SCRIPTS+reader.name),'auxiliary_group_reader_changed')
    seal=h.load('canonical_auxiliary_group_archive',source/SCRIPTS/'Seal-Server15Attempt.py')
    seal.root_identity(DATA,h.ARCHIVE)
    group=f'main-native-e050760b-c{a.group_ordinal:02d}-01'
    native_group.verify(DATA,DATA/'Seals'/group/'pointer.archive.json',seal,COMPILED,source)
    native=h.read(DATA/'Experiments'/group/'result.json')
    output=a.output.resolve()
    h.need(output.parent==CONTROL and not output.exists(),'auxiliary_group_fresh_control_output')
    output.mkdir()
    state=dict(kind='axone_main_auxiliary_group_analysis',schema_version=1,group=group,
        producer_root_commit=a.producer_root_commit,compiled_root_commit=COMPILED,
        reader_root_commit=READER,registration_bin_commit=REGISTRATION,lineage_root_commit=LINEAGE,
        analysis_complete=False,models_executed=False,finished=False,cases=[])
    def save():(output/'state.json').write_text(json.dumps(state,indent=2)+'\n',encoding='utf-8')
    save()
    try:
        for selected,row in sorted(native['cases'].items()):
            native_path=Path(row['native_pointer']['path']);attempt=native_path.parent.name
            analysis_id=attempt+'-analysis-01';analysis=DATA/'Experiments'/analysis_id
            scratch=DATA/'Cache/MainTrainingProjection'/analysis_id;pointer=DATA/'Seals'/analysis_id/'pointer.archive.json'
            h.need(not any(p.exists() for p in (analysis,scratch,pointer)),'auxiliary_group_existing_analysis_no_retry')
            index=h.read(source/h.BASE/'P4/main-axone-training-index.json')
            config=h.read(source/index['configurations'][selected]['workspace_path'])
            pool=DiskCapacity(config['capacity_policy']['registry_directory'])
            ticket=pool.reserve(analysis_id,selected,COMPILED,8*1024**3,str(uuid.uuid4()),purpose='analysis')
            (output/(analysis_id+'-ticket.json')).write_text(json.dumps(dict(path=str(ticket),**record(ticket)),indent=2)+'\n')
            adapter=source/SCRIPTS/'Seal-Server15Attempt.py'
            worker=OwnedWorker(python=sys.executable,entry=reader,
                arguments=['--data-root',str(DATA),'--gate-pointer',str(native_path),'--archive-id',h.ARCHIVE,
                    '--archive-adapter',str(adapter),'--archive-adapter-sha256',h.sha(adapter.read_bytes()),
                    '--output',str(analysis),'--projection-root',str(scratch),
                    '--producer-root-commit',READER,'--registration-bin-commit',REGISTRATION],
                output=DATA/'Reviews'/f'aux-group{a.group_ordinal}-{attempt}-job-01',
                memory_bytes=8*1024**3,maximum_processes=8,maximum_wall_seconds=14400)
            job=worker.wait()
            h.need(job['all_processes_closed'] and not job['descendants_terminated'],'auxiliary_group_reader_not_naturally_closed')
            with redirect_stdout(io.StringIO()):
                seal.seal(SimpleNamespace(data_root=DATA,archive_id=h.ARCHIVE,attempt=analysis,role='analysis',seal_id=analysis_id,
                    maximum_bytes=8*1024**3,maximum_files=1000000))
                seal.verify(SimpleNamespace(data_root=DATA,archive_id=h.ARCHIVE,verify_pointer=pointer,
                    maximum_bytes=8*1024**3,maximum_files=1000000))
            pool.commit_analysis_closed(h.read(ticket)['token'],h.read(pointer),job)
            h.need(job['execution']=='completed' and job['returncode']==0,'auxiliary_group_reader_failed_no_retry')
            parent=h.native_case(DATA,native_path,seal,'training',selected)
            checked=h.training_analysis(DATA,pointer,seal,parent)['result']['training']
            state['cases'].append(dict(case_id=selected,native_pointer=str(native_path),analysis_pointer=str(pointer),
                training_state=checked['state'],training_complete=checked['exact'],presentations=checked['presentations'],
                new_model_executed=False));save()
            print('AUDITED',selected,checked['state'],flush=True)
        h.need(len(state['cases'])==10,'auxiliary_group_all_ten_required')
        state['analysis_complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();print(json.dumps(state))
    return 0 if state['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())

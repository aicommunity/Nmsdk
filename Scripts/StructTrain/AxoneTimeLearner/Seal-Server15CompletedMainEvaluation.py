"""Read and seal all 260 completed P6 outcomes; never launch Train, Cal or Test."""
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
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_completed as c


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','data-root','controller-result','owner-directory','output'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--root-commit',required=True); p.add_argument('--producer-root',required=True)
    p.add_argument('--handoff-projection',type=Path)
    a = p.parse_args(); sys.dont_write_bytecode = True
    c.need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060','server15_required')
    c.need(re.fullmatch('[0-9a-f]{40}',a.producer_root),'published_readback_producer_required')
    for name in (Path(__file__).name,'main_evaluation_completed.py'):
        raw = subprocess.check_output([c.pipeline.binder.GIT,'-C',str(c.CACHE),'show',
            a.producer_root+':'+c.h.SCRIPTS+name],creationflags=0x08000000)
        c.need(Path(__file__).with_name(name).read_bytes().replace(b'\r\n',b'\n') == raw,'unpublished_reader:'+name)
    source = a.source_root.resolve(strict=True)
    seal = c.h.load('completed_main_eval_archive',source/c.h.SCRIPTS/'Seal-Server15Attempt.py')
    data,_,_ = seal.root_identity(a.data_root,c.h.ARCHIVE)
    out = a.output.resolve()
    c.need(out.is_relative_to(data/'Experiments') and not out.exists(),'fresh_archive_output_required')
    if a.handoff_projection is not None:
        projection = a.handoff_projection.resolve()
        c.need(projection.is_relative_to(c.CONTROL) and not projection.exists() and
               not projection.is_relative_to(source),'fresh_handoff_projection_required')
    value = c.collect(source,data,a.root_commit,a.controller_result,a.owner_directory,seal)
    value.update(reader_producer_root=a.producer_root,
                 reader_canonical_lf_sha256=c.h.sha(Path(c.__file__).read_bytes().replace(b'\r\n',b'\n')))
    out.mkdir()
    (out/'result.json').write_text(json.dumps(value,indent=2)+'\n')
    with redirect_stdout(io.StringIO()):
        seal.seal(SimpleNamespace(data_root=data,archive_id=c.h.ARCHIVE,attempt=out,role='analysis',seal_id=out.name,
            maximum_bytes=32*1024**2,maximum_files=100))
    pointer = data/'Seals'/out.name/'pointer.archive.json'
    c.h.verified_pointer(data,pointer,seal,False)
    if a.handoff_projection is not None:
        old = c.h.read(source/c.h.BASE/'P7/engineering-pipeline-source-v1/compute-predecessor.json')
        from Scripts.StructTrain.AxoneTimeLearner import robustness_compute_guard as guard
        guard.contract(old)
        bound = dict(old,schema_version=3,completed_main_evaluation=dict(
            root_commit=a.root_commit,producer_root=value['producer_root'],
            pointer_relative=pointer.relative_to(data).as_posix(),pointer_record=c.record(pointer)))
        guard.contract(bound); c.handoff(data,bound['completed_main_evaluation'],seal)
        projection.mkdir(parents=True)
        target = projection/c.h.BASE/'P7/engineering-pipeline-source-v1/compute-predecessor.json'
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(json.dumps(bound,indent=2)+'\n')
    print(json.dumps(dict(pointer=str(pointer),conditions=260,models_executed=False)))
    return 0


if __name__ == '__main__': raise SystemExit(main())

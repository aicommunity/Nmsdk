"""Contained real peer share audit, with an explicit read-only archive adapter."""
import argparse,importlib.util,json,os,socket,sys
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');SOURCE=CTL/'peer-main231-runtime-source-01';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
sys.dont_write_bytecode=True;sys.path[:0]=[str(SOURCE),str(SDK)]
from shared_archive_reader import SharedArchiveReader
from node_archive_drive import archive_drive
import qualified_axone_runtime as q
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
node=socket.gethostname().upper();assert os.name=='nt'and node in('MINIPC','RYZEN7-5825U')
tag={'MINIPC':'n08','RYZEN7-5825U':'n14'}[node];data=Path(r'Y:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True)
guard=load('peer_read_guard',SDK/'Scripts/StructTrain/AxoneTimeLearner/Run-AxoneMetadataWorker.py').verify_shared_volume
format=load('peer_read_format',SOURCE/'Seal-Server15Attempt.py');rows=[]
with archive_drive(data,guard)as mapping:
    reader=SharedArchiveReader(data,guard,format)
    for name in ('main-evaluation-admission-full-0af2f8e0-'+tag+'-01','bound-control-0af2f8e0-'+tag+'-01','bound-group-0af2f8e0-'+tag+'-p00-01'):
        path=data/'Seals'/name/'pointer.archive.json'
        proof=reader.verify(argparse.Namespace(data_root=data,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=path,maximum_bytes=4*1024**3,maximum_files=20000))
        assert proof['verified']and proof['read_only'];rows.append(dict(archive_relative=path.relative_to(data).as_posix(),**q.record(path),verification=proof))
assert mapping['released']is True
result=dict(kind='axone_actual_peer_shared_archive_reading',complete=True,models_executed=False,execution_node=node,pointers=rows,archive_drive=mapping,
    old_runtime_admission_transferred_to_new_runtime=False,new_scientific_execution_authorized=False)
with(CTL/'peer-main231-shared-archive-read-01/reading.json').open('x')as f:json.dump(result,f,indent=2);f.write('\n')

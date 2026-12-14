"""Own reconstructible P4 reader projections without deleting primary data."""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import shutil
import main_evaluation_lineage as h

def workspace(data,path,native_pointer,analysis_output):
    data=Path(data).resolve(strict=True);path=Path(path).absolute();analysis_output=Path(analysis_output).resolve(strict=True)
    expected=data/'Cache/MainTrainingProjection'/analysis_output.name
    h.need(path==expected and not path.exists() and analysis_output.is_relative_to(data/'Experiments'),
        'main_projection_fresh_owned_cache_required')
    for parent in path.parents:
        if not parent.is_relative_to(data):break
        if parent.exists():h.need(not parent.is_symlink() and not parent.is_junction() and parent.resolve(strict=True)==parent,
            'main_projection_parent_reparse_path')
    native_pointer=Path(native_pointer).resolve(strict=True);h.need(native_pointer.is_relative_to(data/'Seals'),'main_projection_native_pointer_scope')
    path.mkdir(parents=True)
    h.need(path.resolve(strict=True)==expected and all(not p.is_symlink() and not p.is_junction() for p in (path,path.parent)),
        'main_projection_reparse_path')
    owner={'kind':'axone_main_training_projection_cache','schema_version':1,'native_pointer':str(native_pointer),
        'native_pointer_sha256':h.sha(native_pointer.read_bytes()),'analysis_output':str(analysis_output),
        'reconstructible_from_retained_native':True,'primary_native_data_may_be_removed':False}
    (path/'cache.owner.json').write_text(json.dumps(owner,indent=2)+'\n',encoding='utf-8');return path

def remove_verified(data,path,native_pointer,analysis_pointer,seal,closed_worker):
    data,_,_=seal.root_identity(data,h.ARCHIVE);path=Path(path).absolute()
    h.need(closed_worker['kind']=='axone_windows_owned_worker_result' and closed_worker['ownership_scope']=='bound_windows_worker_job' and
        closed_worker['all_processes_closed'] is True,'main_projection_worker_must_be_closed')
    pointer_path=Path(analysis_pointer).resolve(strict=True)
    h.need(pointer_path.is_relative_to(data/'Seals'),'main_projection_analysis_pointer_scope')
    with redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=data,archive_id=h.ARCHIVE,verify_pointer=pointer_path,
        maximum_bytes=64*1024**3,maximum_files=1000000))
    analysis=h.read(pointer_path);h.need(analysis['status']['role']=='analysis' and type(analysis['status']['analysis_complete']) is bool,
        'main_projection_closed_reader_archive_required')
    output=h.member(data,analysis['attempt_relative']);expected=data/'Cache/MainTrainingProjection'/output.name
    h.need(path==expected and path.exists() and path.resolve(strict=True)==expected and path!=path.parent and
        path.is_relative_to(data/'Cache/MainTrainingProjection'),'main_projection_exact_cache_target_required')
    owner=h.read(path/'cache.owner.json');native_pointer=Path(native_pointer).resolve(strict=True)
    h.need(owner=={'kind':'axone_main_training_projection_cache','schema_version':1,'native_pointer':str(native_pointer),
        'native_pointer_sha256':h.sha(native_pointer.read_bytes()),'analysis_output':str(output),
        'reconstructible_from_retained_native':True,'primary_native_data_may_be_removed':False},'main_projection_owner_changed')
    native=h.verified_pointer(data,native_pointer,seal,True)
    total=count=0
    for item in (path,*path.rglob('*')):
        h.need(not item.is_symlink() and not item.is_junction() and item.resolve(strict=True).is_relative_to(expected),
            'main_projection_cache_reparse_or_escape')
        if item.is_file():total+=item.stat().st_size;count+=1
    shutil.rmtree(path)
    h.need(not path.exists(),'main_projection_cache_removal_incomplete')
    return {'kind':'axone_main_projection_cleanup','schema_version':1,'cache_path':str(expected),'removed':True,
        'removed_files':count,'removed_bytes':total,'native_manifest_sha256':native['manifest']['sha256'],
        'analysis_manifest_sha256':analysis['manifest']['sha256'],'primary_native_data_removed':False,'reader_models_executed':False}

"""Read-only verification of the real .15 NTFS archive through a peer share."""
import os,socket
from pathlib import Path
import qualified_axone_runtime as q
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'

class SharedArchiveReader:
    """Explicit peer adapter. It has no sealing or root-identity override API."""
    def __init__(self,data,volume_guard,authority_format):
        q.need(os.name=='nt'and socket.gethostname().upper()in('MINIPC','RYZEN7-5825U'),'shared_reader_actual_peer')
        self.data=Path(data).resolve(strict=True);self.guard=volume_guard;self.format=authority_format
        self.guard(self.data)
    def verify(self,args):
        data=self.data;q.need(Path(args.data_root).resolve(strict=True)==data and args.archive_id==ARCHIVE,'shared_reader_archive')
        marker=self.guard(data);marker_record=self.format.record(data/'archive.root.json')
        path=Path(args.verify_pointer).resolve(strict=True);q.need(path.is_relative_to(data/'Seals'),'shared_reader_pointer_scope')
        pointer=q.read(path)
        q.need(pointer.get('kind')=='axone_server15_archive_pointer'and type(pointer.get('schema_version'))is int and pointer['schema_version']==1 and
            pointer.get('archive_id')==ARCHIVE and pointer.get('volume_serial')==marker['volume_serial']and
            Path(pointer['authoritative_root']).resolve(strict=True)==data,'shared_reader_pointer_identity')
        manifest_path=q.member(data,pointer['manifest_relative']);q.need(self.format.record(manifest_path)==pointer['manifest'],'shared_reader_manifest_hash')
        manifest=q.read(manifest_path)
        q.need(manifest.get('kind')=='axone_server15_attempt_manifest'and type(manifest.get('schema_version'))is int and manifest['schema_version']==1 and
            manifest.get('archive_id')==ARCHIVE and manifest.get('marker')==marker_record and
            manifest.get('attempt_relative')==pointer['attempt_relative'],'shared_reader_manifest_identity')
        attempt=q.member(data,pointer['attempt_relative']);actual,total=self.format.inventory(attempt,args.maximum_bytes,args.maximum_files)
        q.need(actual==manifest['files']and len(actual)==manifest['file_count']==pointer['file_count']and
            total==manifest['total_bytes']==pointer['total_bytes']and
            self.format.terminal(attempt,pointer['status']['role'])==manifest['status']==pointer['status'],'shared_reader_attempt_changed')
        q.need(self.guard(data)==marker and self.format.record(data/'archive.root.json')==marker_record,'shared_reader_volume_changed')
        return dict(verified=True,file_count=len(actual),total_bytes=total,read_only=True,scientific_verdict=None)

"""Private disk-backed verification tables; no per-frame Python dictionary.

Named temporary files stay visible to an owning job's disk-budget monitor.
Only contiguous verified frame/trial ordinals may address these tables.
"""
import struct
import tempfile
import threading
import weakref
from pathlib import Path
from .trace_io import TraceError


class ModelRevisionIndex:
    def __init__(self):
        from .recording_members import MemberPaths
        self.paths=MemberPaths();self.count=0
        self.paths.database.execute('CREATE TABLE revisions(sha TEXT PRIMARY KEY,ordinal INTEGER UNIQUE)')

    def intern(self,sha):
        import re
        if type(sha) is not str or re.fullmatch('[0-9a-f]{64}',sha) is None:
            raise TraceError('recording_model_revision_digest')
        found=self.paths.database.execute('SELECT ordinal FROM revisions WHERE sha=?',(sha,)).fetchone()
        if found is not None:return found[0]
        self.count+=1;self.paths.database.execute('INSERT INTO revisions VALUES(?,?)',(sha,self.count))
        return self.count

    def close(self):self.paths.close()

    def __del__(self):
        if hasattr(self,'paths'):self.paths.close()


class VerificationIndex:
    def __init__(self):
        self.directory=tempfile.TemporaryDirectory(prefix='nmrec-index-')
        root=Path(self.directory.name).resolve(strict=True)
        frames=packets=None
        try:
            frames=(root/'frames.bin').open('x+b')
            packets=(root/'packets.bin').open('x+b')
        except BaseException:
            _close_verification_files(frames,packets,self.directory)
            raise
        self.frames,self.packets=frames,packets
        # Register after TemporaryDirectory's own finalizer. Retained lazy views
        # can survive until interpreter shutdown: close their handles first,
        # including on Windows where an open file cannot be unlinked.
        self._finalizer=weakref.finalize(self,_close_verification_files,frames,packets,self.directory)
        self.count=self.trials=0
        self.sealed=False
        self.lock=threading.Lock()

    def append(self,sequence,checksum):
        if self.sealed or sequence!=self.count or type(checksum) is not bytes or len(checksum)!=32:
            raise TraceError('recording_verification_sequence')
        if self.frames.write(checksum)!=32:
            raise TraceError('recording_verification_index_write')
        self.count+=1

    def begin_trial(self,trial):
        if self.sealed or trial!=self.trials+1:
            raise TraceError('recording_verification_trial_sequence')
        self.trials=trial

    def packet(self,stream,trial,digest):
        if self.sealed or not 1<=trial<=self.trials or not 1<=stream<2**64:
            raise TraceError('recording_verification_packet_identity')
        raw=bytes.fromhex(digest)
        if len(raw)!=32:
            raise TraceError('recording_verification_packet_digest')
        self.packets.seek((trial-1)*40)
        if self.packets.write(struct.pack('<Q',stream)+raw)!=40:
            raise TraceError('recording_verification_index_write')

    def seal(self):
        self.frames.flush();self.packets.flush();self.sealed=True

    def get(self,sequence):
        if not self.sealed:
            raise TraceError('recording_verification_index_not_sealed')
        if type(sequence) is not int or not 0<=sequence<self.count:
            return None
        with self.lock:
            self.frames.seek(sequence*32);raw=self.frames.read(32)
        if len(raw)!=32:
            raise TraceError('recording_verification_index_truncated')
        return raw

    def get_packet(self,key):
        if not self.sealed:
            raise TraceError('recording_verification_index_not_sealed')
        stream,trial=key
        if not 1<=trial<=self.trials:
            return None
        with self.lock:
            self.packets.seek((trial-1)*40);raw=self.packets.read(40)
        if len(raw)==0:
            return None
        if len(raw)!=40:
            raise TraceError('recording_verification_index_truncated')
        actual,=struct.unpack_from('<Q',raw)
        return raw[8:].hex() if actual==stream else None

    def close(self):
        finalizer=getattr(self,'_finalizer',None)
        if finalizer is not None:finalizer()

    def __del__(self):
        self.close()


def _close_verification_files(frames,packets,directory):
    try:
        if frames is not None:frames.close()
    finally:
        try:
            if packets is not None:packets.close()
        finally:directory.cleanup()

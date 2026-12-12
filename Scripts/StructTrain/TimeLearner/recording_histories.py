"""Bounded history deltas; exact binary64 arrays remain recoverable per sample."""
import hashlib
import struct
from .trace_io import TraceError

NAMES=('stimulus_history','spike_history')


def _blocks(values, count, size=4096):
    for offset in range(0,count,size):
        part=values[offset:min(count,offset+size)]
        yield struct.pack('<'+'d'*len(part),*part)


def _hash(values,count):
    result=hashlib.sha256()
    for block in _blocks(values,count): result.update(block)
    return result.digest()


class HistoryWriter:
    def __init__(self):
        self.previous={}

    def append(self,session,stream,timestamp,**histories):
        for name in NAMES:
            values=histories[name];prior=self.previous.get(name)
            append=prior is not None and prior[0]<=len(values) and (prior[0]==0 or _hash(values,prior[0])==prior[1])
            if append and prior[0]==len(values): continue
            offset=prior[0] if append else 0
            if not append or offset<len(values):
                # JSON hex uses 16 bytes per value. Reserve metadata/timestamp
                # space even for the minimum supported 4096-byte chunk.
                size=(session.policy['chunk_bytes']-1024)//16
                first=True
                while first or offset<len(values):
                    count=min(size,len(values)-offset)
                    raw=struct.pack('<'+'d'*count,*values[offset:offset+count])
                    session.append_event(stream,dict(kind='event_history_segment',time=timestamp,
                        history=name,reset=not append and first,offset=offset,total=len(values),binary64_le=raw.hex()))
                    first=False;offset+=count
            self.previous[name]=(len(values),_hash(values,len(values)))


class HistoryReader:
    def __init__(self):
        self.values={name:[] for name in NAMES}
        self.pending={}

    def check_closed(self):
        if self.pending: raise TraceError('recorded_history_segment_incomplete')

    def apply(self,event):
        if event.get('kind')!='event_history_segment': return False
        name=event.get('history');offset=event.get('offset');total=event.get('total')
        if (name not in self.values or type(offset) is not int or type(total) is not int or
                not 0<=offset<=total<=2**53-1 or type(event.get('reset')) is not bool):
            raise TraceError('recorded_history_segment_metadata')
        if event['reset']:
            if offset!=0 or self.pending: raise TraceError('recorded_history_segment_reset')
            self.values[name]=[]
        if (offset!=len(self.values[name]) or self.pending.get(name,total)!=total or
                any(other!=name for other in self.pending)):
            raise TraceError('recorded_history_segment_order')
        text=event.get('binary64_le')
        try: raw=bytes.fromhex(text)
        except (ValueError,TypeError) as error: raise TraceError('recorded_history_segment_bits') from error
        count=len(raw)//8
        if raw.hex()!=text or len(raw)%8 or offset+count>total or (count==0 and total!=0):
            raise TraceError('recorded_history_segment_bits')
        self.values[name].extend(struct.unpack('<'+'d'*count,raw))
        if offset+count==total: self.pending.pop(name,None)
        else: self.pending[name]=total
        return True

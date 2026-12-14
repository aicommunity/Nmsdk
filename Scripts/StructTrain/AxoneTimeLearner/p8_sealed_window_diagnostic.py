"""Diagnostic only. Verify a sealed individual window without assuming run completion."""
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import zlib


def need(ok,reason):
    if not ok:raise ValueError('closed_window_'+reason)


def read_json(raw):
    def pairs(items):
        result=dict(items)
        need(len(result)==len(items),'duplicate_key')
        return result
    def invalid(_):
        raise ValueError('closed_window_nonfinite')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)


def expand(raw):
    need(8<len(raw)<=32*1024**2,'compressed_size')
    size=struct.unpack('>I',raw[:4])[0]
    need(0<size<=32*1024**2,'json_size')
    z=zlib.decompressobj()
    body=z.decompress(raw[4:],size+1)
    need(z.eof and len(body)==size and not z.unused_data and not z.unconsumed_tail,'json_frame')
    return read_json(body)


class SealedWindows:
    def __init__(self,data,attempt,pointer_sha256,support):
        need(re.fullmatch(r'p8-[a-zA-Z0-9-]+',attempt),'attempt')
        self.root=Path(data)/'NativeChecks'/attempt
        self.support=support
        self.used={}
        self.pointer=Path(data)/'Seals'/attempt/'pointer.archive.json'
        self.sha=pointer_sha256
        raw=self.pointer.read_bytes()
        need(hashlib.sha256(raw).hexdigest()==pointer_sha256,'pinned_pointer')
        p=read_json(raw)
        need(p['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and p['volume_serial']=='CC129017' and
             p['attempt_relative']=='NativeChecks/'+attempt and p['manifest_relative']=='Seals/'+attempt+'/manifest.json'
             and p['integrity']=='two_equal_full_inventories' and p['status']['role']=='native' and
             p['status']['process_closure']=='bound_windows_job_closed','sealed_closed_only')
        self.manifest=Path(data)/p['manifest_relative']
        self.pin=p['manifest']
        m=read_json(self.checked(self.manifest,self.pin))
        need(all(p[k]==m[k] for k in ('archive_id','volume_serial','attempt_relative','status','file_count','total_bytes'))
             and len(m['files'])==p['file_count'] and sum(q['bytes'] for q in m['files'].values())==p['total_bytes'],
             'inventory_binding')
        self.files=m['files']
        self.status=p['status']

    def checked(self,path,record):
        need(0<record['bytes']<=32*1024**2 and self.support.record(path)==record,'seal_digest')
        raw=path.read_bytes()
        need(len(raw)==record['bytes'] and hashlib.sha256(raw).hexdigest()==record['sha256'],'immutable_read')
        return raw

    def member(self,name):
        need(name in self.files and (self.root/name).resolve().is_relative_to(self.root.resolve()),'sealed_member')
        self.used[name]=self.files[name]
        return self.root/name

    def raw(self,name):
        return self.checked(self.member(name),self.files[name])

    def verify_after(self):
        need(self.support.record(self.pointer)['sha256']==self.sha and self.support.record(self.manifest)==self.pin and
             all(self.support.record(self.root/k)==v for k,v in self.used.items()),'stable_selection')
        return self.used

    def frame(self,folder,record,name):
        need(record['path']==name,'frame_name')
        path=self.member(folder+name)
        need(self.used[folder+name]==dict(bytes=record['stored_bytes'],sha256=record['stored_sha256']),'frame_binding')
        return path

    def window(self,phase,index,trial,*,local=False):
        from p8_scientific_dense_reading import read_window,same_events,FramedArtifactReader,close
        need(type(index) is int and 0<=index<=256 and trial['end_tick']==30000,'ordinal')
        if phase=='Train':
            folder='native-gate/native/P8ScientificTrainCal/'
            base='train'+str(index)
        else:
            need(phase in ('IndependentTest','HistoricalReadout','ColdTargetReplay') and not local,'phase')
            folder='native-gate/native/P8ScientificEvaluation/'
            base=phase+'_'+str(index)
        entry=expand(self.raw(folder+base+'.json.zlib'))
        need(entry['capture_complete'] is True,'capture')
        if phase=='Train':need(entry['receiver_id']=='R01','one_receiver')
        else:need(entry['phase']==phase and entry['ordinal']==index,'phase_ordinal')
        traces=entry['traces']
        need(set(traces)==({'dense','samples','feedback'} if local else {'dense','samples'}),'trace_set')
        path=self.frame(folder,traces['dense'],base+'.csv.qcf')
        observed=read_window(path.parent,traces,['R01'],trial['source_ticks'])
        need(observed['every_dense_scalar_read'] and observed['samples']==30001 and
             observed['scalars']==450015 and all(e['end_tick']==e['onset_tick']+20 and e['peak']==1
                and not e['right_censored'] for e in observed['source_events']),'whole_clock_and_source')
        neuron,=observed['receivers']
        if phase=='Train':
            same_events(observed['source_events'],entry['source_events'])
            from p8_scientific_parent_reading import training_terminal_prefix
            prefix=training_terminal_prefix(neuron['terminal_events'],entry['terminal_events'],
                observed['source_events'],packet_preserved=entry['packet_preserved'],reasons=entry['reasons'])
        if local:
            ref=traces['feedback']
            reader=FramedArtifactReader(self.frame(folder,ref,base+'-feedback.csv.qcf'),ref)
            rows=csv.reader(reader.lines())
            need(next(rows)==['tick','time','feedback_origin','feedback0','feedback1','feedback2','feedback3'],'feedback_header')
            count=0
            for cells in rows:
                values=list(map(float,cells))
                need(len(values)==7 and all(map(math.isfinite,values)) and values[0]==count and
                     close(values[1],observed['begin']+count/20000),'feedback_grid')
                count+=1
            need(count==30001 and reader.verification(),'full_feedback')
        return dict(phase=phase,ordinal=index,sample_id=trial['sample_id'],source_ticks=trial['source_ticks'],
                    train_prefix=prefix if phase=='Train' else None,terminal_counts=[len(v) for v in neuron['terminal_events']],output_events=len(neuron['neuron_events']),
                    terminal_ticks=[[q['onset_tick'] for q in events] for events in neuron['terminal_events']],
                    output_ticks=[q['onset_tick'] for q in neuron['neuron_events']],dense_scalars=observed['scalars'],
                    feedback_scalars=210007 if local else None,classification_evaluated=False,
                    whole_run_accepted=False,learning_convergence_assessed=False)


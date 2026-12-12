"""Physical byte accounting of a closed nmrec container, without materialization.

Model members contain already compressed serialized objects. Their wire raw
payload size is not the size of the expanded native model or a saving factor.
Scientific validity and performance verdicts belong to the separate A/B audit.
"""
import argparse
import json
from pathlib import Path
from .native_evidence import parse_json_bytes,require
from .runtime import file_record
from .trace_io import FrameReader,iter_trace_records,MAGIC
from .recording_members import PART,metadata


def measure_container(path):
    path=Path(path).resolve(strict=True)
    before=file_record(path)
    groups={name:dict(records=0,raw_payload_bytes=0,stored_bytes=0,logical_members=0,logical_member_bytes=0)
            for name in ('trace','events','model_objects','snapshots','metadata','container_framing')}
    member_category=None;last_end=len(MAGIC);frames=0
    with path.open('rb') as data:
        reader=FrameReader(data)
        for frame in reader:
            end=data.tell()
            category={4:'trace',5:'events',6:'snapshots',8:member_category}.get(frame.kind,'metadata')
            if frame.kind==8:
                require(len(frame.payload)>=PART.size,'recording_storage_member_header')
                offset,total,length=PART.unpack_from(frame.payload)
                if offset==0:
                    require(length>0 and length<=len(frame.payload)-PART.size,'recording_storage_member_header')
                    info=metadata(parse_json_bytes(frame.payload[PART.size:PART.size+length]))
                    member_category='model_objects' if info['source_status']=='model_object' else 'metadata'
                    groups[member_category]['logical_members']+=1
                    groups[member_category]['logical_member_bytes']+=total
                require(member_category is not None,'recording_storage_member_without_start')
                category=member_category
            else:member_category=None
            group=groups[category];group['records']+=1;group['raw_payload_bytes']+=len(frame.payload)
            group['stored_bytes']+=end-frame.offset;last_end=end;frames+=1
        require(reader.complete,'recording_storage_incomplete_container')
    # FrameReader checks the terminal too, but deliberately does not yield it.
    groups['container_framing'].update(records=1,raw_payload_bytes=16,
        stored_bytes=len(MAGIC)+before['size']-last_end)
    summary=None
    with path.open('rb') as data:
        for record in iter_trace_records(data):
            if record['kind']=='recording_status':summary=record
    require(summary is not None and summary['physical_complete'] and summary['lifecycle_closed'],
            'recording_storage_semantic_closure')
    require(file_record(path)==before,'recording_storage_source_changed')
    require(sum(g['stored_bytes'] for g in groups.values())==before['size'],'recording_storage_byte_accounting')
    return dict(kind='nmsdk_recording_storage_accounting',schema_version=1,container=before,
        frames_including_terminal=frames+1,categories=groups,samples=summary['samples'],
        observations=summary['observations'],physical_closure_verified=True,
        categories_follow_declared_record_roles=True,expanded_model_bytes_measured=False,
        scientific_verdict=None,performance_verdict=None)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('container',type=Path)
    parser.add_argument('output',type=Path);args=parser.parse_args(argv)
    result=measure_container(args.container)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
    return 0


if __name__=='__main__':raise SystemExit(main())

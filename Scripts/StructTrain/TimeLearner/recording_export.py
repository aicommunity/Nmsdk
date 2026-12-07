"""Explicit streaming CSV export of one stream/trial; analysis never calls this."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import struct

from .trace_io import iter_trace_records, TraceError, schema_elements


def export_csv(source, destination, *, stream_id, trial_id):
    if any(type(n) is not int or n <= 0 for n in (stream_id,trial_id)):
        raise TraceError('export_stream_and_trial_required')
    source, destination = Path(source), Path(destination)
    pending = destination.with_name(destination.name+'.pending')
    if destination.exists():
        raise FileExistsError(destination)
    schema, seen, closed, rows = None, False, False, 0
    # A failed export keeps a clearly named partial output, never a final CSV.
    with source.open('rb') as data, pending.open('x',encoding='utf-8',newline='') as output:
        for record in iter_trace_records(data):
            if record['kind']=='record' and record['type']==2 and record['stream']==stream_id:
                schema = record['value']
                if 'dimensions' in schema:
                    output.write('time')
                    for column in range(schema_elements(schema)):
                        output.write(',matrix['+str(column)+']')
                    output.write('\r\n')
                else:
                    csv.writer(output).writerow(['time']+[c['name'] for c in schema['channels']])
            elif record['kind']=='record' and record['type']==3 and (record['stream'],record['trial'])==(stream_id,trial_id):
                seen = True
            elif record['kind']=='sample_tile' and (record['stream'],record['trial'])==(stream_id,trial_id):
                if schema is None:
                    raise TraceError('export_schema_missing')
                if record['offset']==0:
                    output.write(format(record['time'],'.17g'))
                code = 'd' if schema['value_type']=='float64' else 'i'
                for value, in struct.iter_unpack('<'+code,record['values']):
                    output.write(','+(format(value,'.17g') if code=='d' else str(value)))
                width = 8 if code=='d' else 4
                if record['offset']+len(record['values'])//width==record['total']:
                    output.write('\r\n'); rows += 1
            elif record['kind']=='record' and record['type']==7 and (record['stream'],record['trial'])==(stream_id,trial_id):
                closed = True
        if not seen or not closed:
            raise TraceError('export_trial_missing_or_open')
        output.flush()
    # Atomic publication with exclusive destination on Windows and POSIX.
    # Filesystems without hard-link support refuse explicitly and retain pending.
    os.link(pending,destination)
    pending.unlink()
    digest = hashlib.sha256()
    with destination.open('rb') as output:
        for block in iter(lambda: output.read(1048576),b''):
            digest.update(block)
    return dict(kind='nmsdk_explicit_csv_export',schema_version=1,stream=stream_id,trial=trial_id,
                samples=rows,trace_schema=schema,bytes=destination.stat().st_size,
                sha256=digest.hexdigest(),scientific_verdict=None)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--stream',type=int,required=True)
    parser.add_argument('--trial',type=int,required=True)
    args = parser.parse_args(argv)
    print(json.dumps(export_csv(args.source,args.destination,stream_id=args.stream,trial_id=args.trial)))


if __name__=='__main__':
    main()

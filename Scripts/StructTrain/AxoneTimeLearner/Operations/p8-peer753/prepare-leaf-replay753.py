"""Extract exact two saved input streams for a finite D4; no model/build/claims."""
import csv
import hashlib
import math
from pathlib import Path
import struct
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer753-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_peer_closed_transport as transport
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_saved_D4_leaf_replay_preparation753' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','compiler_allowed','new_claims_allowed')),'preparation_only753')
ctx=support.PeerControl(753,Path(__file__),P,source_files=8)
OUT=D/'Reviews/p8-leaf-replay753-preparation-01';PRIMARY=D/'Reviews/p8-conduction740-first-reference-01'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-conduction740743-closed/'

def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,compiler_executed=False,
        scientific_runtime_admitted=False,new_claims_created=False,whole_D1_execution_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        for stage in (740,743):
            for name in ('owner.json','verification.json'):
                path=C/('p8-peer'+str(stage)+'-aqua3060-01')/name
                support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+str(stage)+'/'+name),'exact_closed740743')
        checked=support.read(C/'p8-peer743-aqua3060-01/verification.json')
        support.need(checked['complete'] is checked['baseline_numerical_equivalence_for_recorded_window'] is True and
            checked['whole_D1_execution_accepted'] is checked['cleanup_accepted'] is False and
            support.natural(support.read(C/'p8-peer743-aqua3060-01/owner.json')),'accepted_retained743_not_full_D1')
        expected=support.read(checked['intermediate_reading']['path'])
        support.need(support.record(checked['intermediate_reading']['path'])==
            {k:checked['intermediate_reading'][k] for k in ('bytes','sha256')},'exact_accepted21site_reading')
        before,total=transport.inventory(PRIMARY,512*1024**2,10000)
        import p8_cohort_independent_reading as loader
        context=C/'p8-reader607-context-frozen-01';proof=support.read(context/'verification.json')
        support.need(support.record(context/'verification.json')==P['context_proof'] and
            support.record(context/'owner.json')==P['context_owner'] and proof['complete'] is True and
            support.natural(support.read(context/'owner.json')),'qualified607_context')
        loader.load_reader_context(context/'modules',proof['records'])
        from p8_scientific_artifact_reading import Study
        from Scripts.StructTrain.AxoneTimeLearner.framed_artifacts import FramedArtifactReader
        passive=support.load('D4_preparation753_passive',OWN/'p8_conduction_passive_reading.py')
        study=Study(PRIMARY/'native-gate/native/P8ConductionPassiveDiagnostic')
        support.need(study.summary['complete'] is False and study.summary['reason']==
            'invalid_axone_arbor_source: explicit quiescent Reset required','original_negative_cleanup_preserved')
        train=study.json('train0.json');reference=study.json('intermediate-trace.json');sites=study.json('passive-sites.json')
        detail=passive.read_intermediate(study.root,reference,sites,train['traces']['dense'])
        detail['interpretable_against_baseline']=True
        support.need(detail==expected,'full21site_reading_equals_accepted743')
        reader=FramedArtifactReader(study.root/reference['dense']['path'],reference['dense'])
        stream=csv.reader(reader.lines());header=next(stream)
        leaf_column=header.index('Leaf1.Segment1_input');stem_column=header.index('Stem.Segment1_output')
        selected=[0,1]+[n for n,name in enumerate(header) if name.startswith('Leaf1.')]
        support.need(len(selected)==15,'all_five_leaf_sites_and_membrane_values')
        paths=[OUT/'A-leaf-input.binary64.csv',OUT/'B-generator-input.binary64.csv',OUT/'A-expected-leaf.csv']
        digests=[hashlib.sha256(),hashlib.sha256()];rows=0
        with paths[0].open('x',encoding='ascii',newline='') as a,paths[1].open('x',encoding='ascii',newline='') as b,paths[2].open('x',encoding='ascii',newline='') as expected_stream:
            writers=[csv.writer(a,lineterminator='\n'),csv.writer(b,lineterminator='\n')];target=csv.writer(expected_stream,lineterminator='\n')
            for writer in writers:writer.writerow(['tick','input_binary64_big_endian'])
            target.writerow([header[n] for n in selected])
            for cells in stream:
                support.need(rows<30001 and len(cells)==len(header),'complete_bounded_rows')
                values=[float(v) for v in cells]
                support.need(values[0]==rows and all(math.isfinite(v) for v in values),'finite_exact_tick_stream')
                support.need(struct.pack('>d',values[leaf_column])==struct.pack('>d',values[stem_column]),'actual_leaf_input_equals_shared_stem_output')
                for writer,digest,v in zip(writers,digests,(values[leaf_column],values[2])):
                    raw=struct.pack('>d',v);writer.writerow([rows,raw.hex()]);digest.update(raw)
                target.writerow([cells[n] for n in selected]);rows+=1
        support.need(rows==30001,'all30001_input_values');framed=reader.verification()
        # Independently decode every written value and compare against a second
        # complete pass of the immutable source; the files, not just a promise,
        # must preserve the binary64 stream. No event-based reconstruction.
        replay_reader=FramedArtifactReader(study.root/reference['dense']['path'],reference['dense'])
        source_rows=csv.reader(replay_reader.lines());support.need(next(source_rows)==header,'same_second_pass_header')
        with paths[0].open(encoding='ascii',newline='') as a,paths[1].open(encoding='ascii',newline='') as b:
            outputs=[csv.reader(a),csv.reader(b)]
            for output in outputs:support.need(next(output)==['tick','input_binary64_big_endian'],'binary64_payload_header')
            for tick,cells in enumerate(source_rows):
                for output,column in zip(outputs,(leaf_column,2)):
                    row=next(output,None);support.need(row is not None and row[0]==str(tick) and len(row)==2 and
                        bytes.fromhex(row[1])==struct.pack('>d',float(cells[column])),'actual_full_written_payload_bit_equality')
            support.need(all(next(output,None) is None for output in outputs),'no_extra_payload_values')
        replay_reader.verification()
        for name,value_json in (('original-case.json',study.json('case.json')),('original-initial-fingerprints.json',study.json('initial-fingerprints.json'))):
            support.save(OUT/name,value_json)
        descriptor=dict(kind='axone_D4_two_saved_stream_preparation',schema_version=1,samples=rows,frequency_hz=20000,
            source_primary=str(PRIMARY),source_intermediate_reference=reference['dense'],source_frame_verification=framed,
            original_743_verification=support.ref(C/'p8-peer743-aqua3060-01/verification.json'),
            inputs=[dict(condition=condition,record=support.ref(path),decoded_binary64_sha256=digest.hexdigest())
                for condition,path,digest in zip(('A_recorded_first_leaf_input','B_recorded_generator_output'),paths[:2],digests)],
            expected_leaf_trace=support.ref(paths[2]),original_case=support.ref(OUT/'original-case.json'),
            original_initial_fingerprints=support.ref(OUT/'original-initial-fingerprints.json'),
            every_saved_input_value_bit_exactly_verified=True,initial_profile_and_A_trace_equivalence_required_before_B_interpretation=True,
            source_packet_reconstructed_from_events=False,models_executed=False,scientific_runtime_admitted=False,
            whole_D1_execution_accepted=False)
        support.save(OUT/'prepared-inputs.json',descriptor)
        support.need(transport.inventory(PRIMARY,512*1024**2,10000)[0]==before and
            all(support.record(context/'modules'/name)==row for name,row in proof['records'].items()),'source_primary_and_reader_context_unchanged')
        support.need(sum(p.stat().st_size for p in OUT.iterdir() if p.is_file())<=P['maximum_output_bytes'],'finite_derived_output')
        value.update(complete=True,prepared_inputs=support.ref(OUT/'prepared-inputs.json'),samples_per_input=rows,
            written_input_streams=2,full_written_binary64_values_verified=2*rows,source_primary_unchanged=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

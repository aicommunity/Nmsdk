import json,sys,struct,subprocess,hashlib,os
from pathlib import Path
source,output=sys.argv[1:];sys.path.insert(0,source);out=Path(output).parent;binary=Path(__file__).parent/'recording_recognition_reader';binary.chmod(0o700)
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries
from Scripts.StructTrain.TimeLearner.trace_io import FrameReader,TraceSessionWriter,iter_recognition_samples
from Scripts.StructTrain.TimeLearner.recording_histories import HistoryWriter
libraries=resolved_libraries(binary);before=[file_record(Path(r['path'])) for r in libraries];executable=file_record(binary)
(out/'cpp-runtime.json').write_text(json.dumps(dict(executable=executable,resolved_libraries=before,scope='Standalone codec contract; no native scientific execution or loaded-process capture claimed'),indent=2)+'\n',encoding='utf-8')
def expected(row):
 if row<3:
  x=[float(i)/2000. for i in range(140000)]
  if row>0:x[0]=-0.
  if row==2:x.append(.77)
  return x
 return [-0.,.5] if row==4 else []
def bits(values):return struct.pack('<'+'d'*len(values),*values)
cpp=out/'cpp.nmrec';r=subprocess.run([str(binary),'histories',str(cpp)],capture_output=True,check=True,timeout=300);assert not r.stderr;info=json.loads(r.stdout)
with cpp.open('rb') as f:
 reader=FrameReader(f);frames=list(reader);assert reader.complete
checksums={frame.sequence:frame.checksum for frame in frames}
with cpp.open('rb') as f:
 samples=list(iter_recognition_samples(f,info['reference'],info['schema'],info['packet'],checksums))
assert len(samples)==5
for row,sample in enumerate(samples):
 assert bits(sample['stimulus_history'])==bits(expected(row)) and sample['spike_history']==[]
 assert bits([sample['time'],sample['stimulus'],*sample['soma'],sample['lt_output']])==bits([row/2000.,float(row),-0.,1.])
python=out/'python.nmrec';packet=dict(trial_id='segmented',sample_count=5,source_observation_schema=1)
with python.open('xb') as f:
 session=TraceSessionWriter(f,dict(synthetic_codec_fixture=True));stream=session.register_stream([dict(name=n,units='raw',source='codec_fixture') for n in ['stimulus','soma0','lt_output']])
 reference=dict(stream=stream,trial=1,channels=1,offset=session.writer.offset,sequence=session.writer.sequence,preceding_raw_bytes=session.writer.raw_bytes)
 session.begin_trial(stream,dict(trial_id='segmented'));histories=HistoryWriter()
 for row in range(5):
  histories.append(session,stream,row/2000.,stimulus_history=expected(row),spike_history=[]);session.append_sample(stream,row/2000.,[float(row),-0.,1.])
 session.end_observation(stream,complete=True,valid=True,reason='fixture',packet=packet);session.end_run(dict(execution='completed'))
metadata=out/'python-reference.json';metadata.write_text(json.dumps(dict(reference=reference,packet=packet)),encoding='utf-8')
r=subprocess.run([str(binary),'read-histories',str(python),str(metadata)],capture_output=True,check=True,timeout=300);assert not r.stderr and r.stdout.strip()==b'python_history_fixture_verified'
assert file_record(binary)==executable and [file_record(Path(r['path'])) for r in libraries]==before
q=dict(kind='recording_cross_language_checks',schema_version=1,testsRun=2,test_ids=['CrossLanguage.CppWriterPythonReader.ExactHistoriesAndSampleBits','CrossLanguage.PythonWriterCppReader.ExactHistories'],failures=[],errors=[],skipped=[],samples_each_direction=5,largest_history=140001,signed_zero_prefix_rewrite_append_and_empty_reset=True,cpp_executable_sha256=executable['sha256'],cpp_container_sha256=hashlib.sha256(cpp.read_bytes()).hexdigest(),python_container_sha256=hashlib.sha256(python.read_bytes()).hexdigest(),source_commit='7e6929ade6ef8c65255c3040b4257432da90af6d',cpp_binary_source_job='Recording-PortableContract-20261211-f9',cpp_rdk_commit='82e296a345fe856b3cdbacbd697512762d4df0e8',cpp_source_qualification='RecordingWireSourceQualification-20261211-v1.json',native_execution=False,full_R1_R4_acceptance=False,scientific_verdict=None)
Path(output).write_text(json.dumps(q,indent=2)+'\n',encoding='utf-8')

"""Declare whole passive-network archive checks and shared serializer regressions."""
from __future__ import annotations
import hashlib
import argparse
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'
SHARED='Tests/Integration/Libraries/Test_PulseLib_ModelArchive.cpp'

def record(path):
    data=(ROOT/path).read_bytes().replace(b'\r\n',b'\n')
    return {'workspace_path':path,'canonical_lf_bytes':len(data),'canonical_lf_sha256':hashlib.sha256(data).hexdigest()}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--version',type=int,choices=(1,2,3,4),default=4)
    version=parser.parse_args().version
    source=(ROOT/CPP).read_text(encoding='utf-8');shared=(ROOT/SHARED).read_text(encoding='utf-8')
    ids=[]
    for suite,count in (('AxoneNativeProbeCheck',10),('AxoneReadoutCheck',7),('AxoneNetworkArchiveCheck',5)):
        cases=re.findall(r'TEST_F\('+suite+r',\s*(\w+)\)',source)
        if len(cases)!=count:raise ValueError('archive fixture inventory changed: '+suite)
        ids.extend(suite+'.'+name for name in cases)
    direct=[suite+'.'+name for suite,name in re.findall(r'TEST\(\s*(\w+),\s*(\w+)\)',shared)
            if (suite,name)!=('TimeLearnerModelArchive','FreshProcessImport')]
    parameterized=re.findall(r'TEST_P\(NativeArchive,\s*(\w+)\)',shared)
    if len(direct)!=13 or len(parameterized)!=6:raise ValueError('shared serializer regression inventory changed')
    ids+=direct+['SingleRate/NativeArchive.'+name+'/'+str(index) for name in parameterized for index in (0,1)]
    if len(ids)!=47 or len(set(ids))!=47:raise ValueError('whole archive case count changed')
    files=[CPP,SHARED,'Tests/Integration/Libraries/CMakeLists.txt','Tests/Integration/Support/ConsoleLikeInit.h',
           'Scripts/StructTrain/AxoneTimeLearner/Validate-Server15UnifiedStages.ps1',
           'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/unified-validation-dependencies-v1.json',
           *('Libraries/Nmsdk-PulseLib/Core/'+name for name in (
               'TimeLearner/AxoneNetworkArchive.h','TimeLearner/ModelArchive.h','TimeLearner/ModelArchive.cpp',
               'TimeLearner/AxoneNativeReadout.h','TimeLearner/AxoneNativeReadout.cpp','TimeLearner/AxoneNativeProbe.cpp',
               'TimeLearner/ModelIdentity.cpp','TimeLearner/NativeOperationChecks.h','TimeLearner/NativeCalculationPolicy.h',
               'NAxoneTreeChain.cpp','NDatasetMatrix.cpp','TimeLearner/StorageProfiles.cpp'))]
    value={'kind':'axone_network_archive_contract','schema_version':1,'protocol_id':f'P6-network-archive-v{version}',
           'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents','expected_test_ids':ids,
           'source_records':[record(path) for path in files],'archive_checks':5,'readout_and_probe_regressions':17,
           'shared_archive_regressions':25,
           'physical_fixture':{'source_class':'NPulseGeneratorTransit','dataset_class':'NDatasetMatrix',
               'frequency_hz':2000,'source_isi_s':[.01,.04,.08],'source_amplitude':1.,'source_width_s':.001,
               'source_repeat_delay_s':2.,'path_count':2,'source_events':3,'window_end_tick':600,'samples':601,
               'whole_stream_to_every_path':True,'receiver_capacity_f':1e-9,'receiver_threshold':1.,
               'overlays':{'First.Delay1.DelayTime':.007,'Neuron.Dendrite1_1.ExcChannel.Capacity':2.5e-9,
                           'Neuron.Dendrite2_1.ExcSynapse1.Resistance':43e6},
               'scope':'Manual heterogeneous physical overlays on the earlier sparse engineering fixture; no training or main M=4 experiment.'},
           'archive':{'kind':'axone_network_archive','schema_version':1,'dynamic_checkpoint':False,'training_attested':False,
               'lineage_role':'external_reference_only','root_components':['DatasetMatrix','Axon','Neuron'],
               'closure':'Complete native graph, direct cross-root links, actual class images and structural class selectors.',
               'fresh_import':'Existing empty cold top-level NModel at the archived frequency; late failures require discarding new owner/storage.'},
           'new_checks':['Export preserves source objects, model semantics, native lifecycle and environment clock.',
               'Same-storage import preserves every semantic node/link and every actual signal sample in two full windows.',
               'Wrong outer digest, unknown field and stale native XML digest reject before owner graph loading.',
               'Populated, wrong-clock and initialized owners are rejected.',
               'Fresh child process starts without the parent private images, imports the complete closure and reproduces all CSV bytes.'],
           'fresh_child':{'test_filter':'AxoneNetworkArchiveProcess.FreshImport','direct_root_inventory_member':False,
               'maximum_wall_seconds':120,'explicit_environment_paths':['AXONE_NETWORK_ARCHIVE_CHILD_INPUT','AXONE_NETWORK_ARCHIVE_CHILD_EXPECTED',
                   'AXONE_NETWORK_ARCHIVE_CHILD_CSV','AXONE_NETWORK_ARCHIVE_CHILD_RESULT'],
               'separate_events_log_and_output':True,'executable':'Same exact native test executable; child remains inside the owned Windows Job.'},
           'maximum_wall_seconds':7200,'maximum_memory_bytes':2*1024**3,'maximum_expected_primary_bytes':512*1024**2,
           'native_execution_performed':False,'scientific_result':None,'training':False,'classification':False,
           'limitations':['Source preparation requires server compilation, native execution, independent archive checks and actual figure QA.',
               'Fresh process on the same frozen runtime is not a clean-source final program replay or cross-host proof.',
               'No active trainer state, parameter lease, mid-presentation checkpoint or portable training attestation is restored.',
               'The first version supports one ordinary source, one axonal tree and one receiver; P8 needs explicit extended scope.']}
    target=ROOT/f'{BASE}/protocols/P6-network-archive-v{version}.json'
    payload=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if target.exists() and target.read_bytes()!=payload:raise FileExistsError('publish a new whole-network archive contract')
    target.write_bytes(payload);print(json.dumps({'source_native_cases':47,'model_execution_performed':False}))

if __name__=='__main__':main()

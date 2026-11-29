"""Prepare source inputs and a closed composition/growth contract; never run a model."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'

def sha(raw):return hashlib.sha256(raw).hexdigest()
def encode(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def put(path,value):
    raw=encode(value)
    if path.exists() and path.read_bytes().replace(b'\r\n',b'\n')!=raw:raise FileExistsError('retain the old declaration and use a new version: '+str(path))
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)

def sections(kind,grown=False):
    def section(name,parent,carrier,count,tap=0):
        result={'id':name,'parent':parent,'carrier':carrier,'segments':count,'attach_segment':tap}
        if carrier=='NAxoneChainAndDelay':result['internode_delay_s']=.002
        return result
    if kind=='mixed':return [section('Root','','NAxoneChain',1)]+[section('Leaf'+str(i),'Root','NAxoneChainAndDelay',3,1) for i in range(1,5)]
    carrier='NAxoneChain' if kind=='chain' else 'NAxoneChainAndDelay'
    return [section('Root','',carrier,2),section('Left','Root',carrier,7 if grown else 3,1),section('Right','Root',carrier,2,2)]

def topology(kind,grown=False):
    ports=({'main':'Leaf4',**{'p'+str(i):'Leaf'+str(i) for i in range(1,5)},'trunk':'Root'} if kind=='mixed' else
           {'left':'Left','main':'Left','right':'Right','trunk':'Root'})
    return {'schema_version':1,'sections':sections(kind,grown),'ports':ports,'output_port':'main'}

def conditions():
    header=ROOT/'Tests/Integration/Libraries/AxoneHistoricalTargets.inc';raw=header.read_bytes().replace(b'\r\n',b'\n')
    targets={int(span):([float(v.strip()) for v in values.split(',')],digest) for span,values,digest in
             re.findall(r'\{(25|480), \{([^}]+)\}, "([0-9a-f]{64})"\}',raw.decode())}
    if set(targets)!={25,480} or any(len(t[0])!=4 for t in targets.values()):raise RuntimeError('historical_source_header_changed')
    cases=[]
    def append(kind,span,frequency,grow):
        item={'id':kind+('_growth' if grow else '')+f'_span{span}_f{frequency}',
              'topology_kind':kind,'span_ms':span,'frequency_hz':frequency,'grow_left':grow,
              'source_isi_s':targets[span][0],'historical_recipe_sha256':targets[span][1],
              'samples_per_window':frequency*3//2+1,'windows':2 if grow else 1,'topology_before':topology(kind)}
        item['first_delay1_overrides_s']=({'Leaf1':.027,'Leaf2':.02275,'Leaf3':.01465,'Leaf4':.002} if kind=='mixed' else
                                            {} if kind=='chain' else {'Root':.002,'Left':.002,'Right':.002})
        if grow:item['topology_after']=topology(kind,True)
        cases.append(item)
    for kind in ('chain','chain_delay','mixed'):
        for span in (25,480):
            for frequency in (20000,40000):append(kind,span,frequency,False)
    for kind in ('chain','chain_delay'):
        for frequency in (20000,40000):append(kind,25,frequency,True)
    return {'kind':'axone_tree_physical_equivalence_conditions','schema_version':1,
            'condition_generator':'Scripts/StructTrain/AxoneTimeLearner/generate_tree_physical_contract.py',
            'historical_header_canonical_lf_sha256':sha(raw),'node_capacity_f':25e-12,'node_lt_time_constant_s':.00144,
            'node_lt_threshold':.02,'node_lt_threshold_off':0.,'node_lt_pulse_amplitude':1.,'node_lt_integrate':True,
            'node_lt_stabilize':True,'node_membrane_base_class':'NPMembraneBio','node_lt_base_class':'NPLTZone',
            'source_dataset_class':'NDatasetMatrix','source_generator_class':'NPulseGeneratorTransit','source_state_generation':2,
            'source_amplitude':1.,'source_width_s':.001,'source_repeat_delay_s':2.,'source_frequency_deviation':0.,'duration_s':1.5,
            'source_routing':'the same entire pulse packet on both graphs; no ordinal routing',
            'clock_reset':'rewind and explicitly reset the whole graph before each window',
            'comparison':'binary64 bits for every recorded membrane, LT, delay, node and terminal pair at every tick',
            'growth':'only Left grows 3 to 7, after a complete quiet window; preserve old nodes and port endpoints',
            'nontriviality':'every section must have a nonzero terminal response; actual front counts are retained without asserting packet identity',
            'independent_training_replicates':0,'training_performed':False,'classification_evaluated':False,
            'cases':cases,'total_cases':16,'total_windows':20,'total_actual_samples_expected':900020,
            'scientific_result':None,'models_executed_by_generator':False}

def source_paths(condition):
    return [condition,'Tests/Integration/Libraries/Test_PulseLib_AxoneTreePhysicalStudy.cpp',
            'Tests/Integration/Libraries/AxoneHistoricalTargets.inc','Tests/Integration/Support/AxoneStudyArtifacts.h',
            'Tests/Integration/Libraries/CMakeLists.txt','Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
            'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py',
            'Scripts/StructTrain/AxoneTimeLearner/generate_tree_physical_contract.py',
            'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15TreePhysicalStudy.py',
            'Scripts/StructTrain/AxoneTimeLearner/Plot-Server15TreePhysicalStudy.py',
            'Scripts/StructTrain/AxoneTimeLearner/Validate-Server15TreePhysicalStudy.ps1',
            'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15NativeProbeCost.py',
            'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py',
            'Docs/StructTrain/AxoneTimeLearner/TreePhysicalEquivalenceProtocol.ru.md',
            *['Libraries/Nmsdk-PulseLib/Core/'+s for s in ('NAxoneTreeChain.h','NAxoneTreeChain.cpp','NAxoneChain.cpp',
                'NAxoneChainAndDelay.cpp','NAxoneSegment.cpp','NAxoneDelay.cpp','NDatasetBase.cpp','NPulseGenerator.cpp',
                'TimeLearner/AxoneNodeStorageProfile.h','TimeLearner/AxoneNodeStorageProfile.cpp',
                'TimeLearner/ModelIdentity.cpp','TimeLearner/NativeCalculationPolicy.h')]]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--version',type=int,default=1);p.add_argument('--inputs-only',action='store_true');a=p.parse_args()
    if a.version<1:raise ValueError('positive protocol version required')
    name=BASE+'/P2/tree-physical-equivalence-v1/conditions.json';value=conditions();put(ROOT/name,value)
    if not a.inputs_only:
        records=[]
        for path in source_paths(name):
            raw=(ROOT/path).read_bytes().replace(b'\r\n',b'\n');records.append({'workspace_path':path,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':sha(raw)})
        protocol={'kind':'axone_tree_physical_equivalence_contract','schema_version':1,
            'protocol_id':f'P2-tree-physical-equivalence-v{a.version}','status':'declared_before_model_execution',
            'condition_workspace_path':name,'source_records':records,'test_target':'Test_PulseLib_StorageComponents',
            'expected_test_ids':['A2Physical/AxoneTreePhysicalStudy.ComparesEveryNodeAndPreservesQuietGrowth/'+c['id'] for c in value['cases']],
            'expected_windows':20,'expected_actual_samples':900020,'maximum_wall_seconds':7200,
            'maximum_memory_bytes':4294967296,'maximum_expected_primary_bytes':2147483648,
            'training_performed':False,'classification_evaluated':False,'scientific_result':None,'models_executed_by_generator':False}
        put(ROOT/BASE/f'protocols/P2-tree-physical-equivalence-v{a.version}.json',protocol)
    print(json.dumps({'native_cases':16,'windows':20,'models_executed':False,'contract_frozen':not a.inputs_only}))
if __name__=='__main__':main()

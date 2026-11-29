"""Select a bounded follow-up profile from sealed recovery evidence; never run a model."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import socket
import sys
import traceback

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')

def select(rows):
    capacities=(1e-9,2.5e-10,2.5e-11);taus=(.00144,.00036);frequencies=(20000,40000);gaps=(2,4,8,16,32,80)
    require(len(rows)==72 and all(row['capture_valid'] is True for row in rows),'complete_recovery_rows_required')
    inventory={(row['frequency_hz'],row['capacity_f'],row['lt_time_constant_s'],row['gap_ms']) for row in rows}
    require(inventory=={(f,c,t,g) for f in frequencies for c in capacities for t in taus for g in gaps},'recovery_factor_inventory_changed')
    ranking=[]
    for c in capacities:
        for t in taus:
            selected=[row for row in rows if row['capacity_f']==c and row['lt_time_constant_s']==t]
            controls=all(not row['phases']['silent']['output_events'] and
                         len(row['phases']['first_only']['output_events'])==len(row['phases']['second_only']['output_events'])==1 and
                         all(not event['right_censored'] for name in ('first_only','second_only')
                             for event in row['phases'][name]['output_events']) for row in selected)
            clean=[{'frequency_hz':row['frequency_hz'],'gap_ms':row['gap_ms']} for row in selected if row['operational_clean_pair']]
            changes=int(c!=1e-9)+int(t!=.00144)
            rank=[-sum(item['gap_ms']==2 for item in clean),-len(clean),changes,
                  abs(math.log(c/1e-9)),abs(math.log(t/.00144))]
            ranking.append({'capacity_f':c,'lt_time_constant_s':t,'controls_eligible':controls,
                            'clean_pair_conditions':clean,'clean_pair_count':len(clean),
                            'clean_2ms_frequency_count':-rank[0],'parameter_changes_from_baseline':changes,'rank':rank})
    ranking.sort(key=lambda row:(not row['controls_eligible'],row['rank'],row['capacity_f'],row['lt_time_constant_s']))
    winner=next((row for row in ranking if row['controls_eligible']),None)
    return winner,ranking

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','analysis-pointer','archive-adapter','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter)==args.archive_adapter_sha256,'archive_adapter_changed')
    spec=importlib.util.spec_from_file_location('axon_profile_archive',args.archive_adapter)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_profile_selection_output_required')
    output.mkdir(parents=True,exist_ok=False)
    result={'kind':'axone_profile_selection','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
            'producer_sha256':sha(Path(__file__)),'model_executed':False,'training':False,'carrier_selected':False}
    try:
        adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=args.analysis_pointer,
                                         maximum_bytes=4*1024**3,maximum_files=20000))
        pointer=read(args.analysis_pointer)
        require(pointer['status']['role']=='analysis' and pointer['status']['analysis_complete'] is True,'sealed_complete_analysis_required')
        analysis_path=data/pointer['attempt_relative']/'result.json';analysis=read(analysis_path)
        require(analysis['kind']=='axone_recovery_matrix_analysis' and analysis['analysis_complete'] is True and
                analysis['nonfactor_physics_unchanged'] is True,'verified_recovery_analysis_required')
        winner,ranking=select(analysis['rows'])
        selection={'kind':'axone_followup_profile_input','schema_version':1,'selection_rule':'recovery-followup-ranking-v1',
                   'source_analysis_manifest_sha256':pointer['manifest']['sha256'],'source_analysis_result_sha256':sha(analysis_path),
                   'source_model_commit':analysis['source_commit'],'selection_available':winner is not None,
                   'selected_profile':None if winner is None else {'capacity_f':winner['capacity_f'],'lt_time_constant_s':winner['lt_time_constant_s'],
                       'membrane_base_image':'NPMembraneBio','ltzone_base_image':'NPLTZone','threshold':.02,'threshold_off':0,
                       'pulse_amplitude':1,'UseLTZIntegtation':True,'UseSpikeStabilizer':True},
                   'ranking':ranking,'full_packet_conduction_verified':False,'final_carrier_choice':False,
                   'interpretation':'A deterministic exploratory follow-up input; not an independently confirmed optimum or physiological morphology calibration.'}
        write(output/'profile.input.json',selection)
        result.update(analysis_complete=True,selection_available=winner is not None,
                      source_analysis_manifest_sha256=pointer['manifest']['sha256'],
                      source_analysis_result_sha256=sha(analysis_path),input_sha256=sha(output/'profile.input.json'),
                      input_bytes=(output/'profile.input.json').stat().st_size,ranking=ranking,
                      selected_profile=selection['selected_profile'])
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    write(output/'result.json',result)
    print(json.dumps({key:result.get(key) for key in ('analysis_complete','selection_available','selected_profile','error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())

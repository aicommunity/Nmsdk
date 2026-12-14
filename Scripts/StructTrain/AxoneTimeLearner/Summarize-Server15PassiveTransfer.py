"""Export only measured passive-transfer points; never interpolate missing lengths."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import socket


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    assert socket.gethostname().upper()=='AQUA3060'
    data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
    control=Path(r'C:\Projects\nmsdk-axone-control')
    assert args.output.resolve().is_relative_to(control) and not args.output.exists()
    path=control/'Seal-Server15Attempt-passive-transfer-v1.py'
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='617a54a6e267ae560973a65db52ba2c5ee546c76632880079aba604def2d6a28'
    spec=importlib.util.spec_from_file_location('passive_summary_archive',path)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    pointers=[]
    for name in ('passive-transfer-full-9db86b41-01','passive-transfer-full-9db86b41-01-analysis-01'):
        pointer=data/'Seals'/name/'pointer.archive.json'
        adapter.verify(argparse.Namespace(data_root=data,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
            verify_pointer=pointer,maximum_bytes=8*1024**3,maximum_files=20000))
        pointers.append(json.loads(pointer.read_bytes()))
    native,audit=pointers
    assert native['status']['native_checks_passed'] is True and audit['status']['analysis_complete'] is True
    analysis_path=data/audit['attempt_relative']/'result.json'
    analysis=json.loads(analysis_path.read_bytes())
    assert analysis['kind']=='passive_dendritic_transfer_analysis' and analysis['analysis_complete'] is True
    assert analysis['input_manifest_sha256']==native['manifest']['sha256']
    assert analysis['producer_sha256']=='1091a81ed596133f6f7d73e7d4985c54a1f9297c37ffbac8b71de211fe56aa11'
    assert len(analysis['rows'])==20 and analysis['source_windows']==20
    assert type(analysis['all_actual_samples_checked']) is int and analysis['all_actual_samples_checked']==600020
    rows=[]
    for record in analysis['rows']:
        assert len(record['soma'])==4 and all(s==record['soma'][0] for s in record['soma'])
        row={key:value for key,value in record.items() if key not in ('soma','comparator')}
        row.update(measured_soma_feature=record['soma'][0],four_soma_features_equal=True,
            comparator_feature_equal=record['comparator']==record['soma'][0])
        rows.append(row)
    summary={'kind':'passive_transfer_measured_point_summary','schema_version':1,'model_executed':False,
        'source_native_manifest_sha256':native['manifest']['sha256'],'source_analysis_manifest_sha256':audit['manifest']['sha256'],
        'source_analysis_sha256':hashlib.sha256(analysis_path.read_bytes()).hexdigest(),
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'source_pattern_impulses':1,'frequency_hz':20000,'window_s':1.5,'samples_per_condition':30001,
        'synapses_per_bank':1,'resistance_ohm':86e6,'threshold':1.,
        'additional_delay_reference':'measured L=1 peak at the same capacity',
        'eligible_points':sum(r['delay_map_eligible'] for r in rows),'rows':rows,
        'limitations':['Only declared powers-of-two lengths were measured; no interpolation.',
            'No training, M=4 overlap, classification or time-step convergence was established.',
            'Missing or clipped points do not establish physical impossibility.',
            'This summary is not an executable main-study contract.']}
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(summary,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'output_sha256':hashlib.sha256(args.output.read_bytes()).hexdigest(),
        'measured_points':len(rows),'eligible_points':summary['eligible_points'],'model_executed':False}))


if __name__=='__main__':main()

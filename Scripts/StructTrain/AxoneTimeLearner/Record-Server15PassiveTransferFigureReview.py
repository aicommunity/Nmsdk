"""Record the completed Codex visual inspection; artifact checks do not perform that inspection."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import socket


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record-reviewed-png',type=int,required=True)
    args=parser.parse_args()
    assert args.record_reviewed_png==10 and socket.gethostname().upper()=='AQUA3060'
    data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');control=Path(r'C:\Projects\nmsdk-axone-control')
    adapter_path=control/'Seal-Server15Attempt-passive-transfer-v1.py'
    assert hashlib.sha256(adapter_path.read_bytes()).hexdigest()=='617a54a6e267ae560973a65db52ba2c5ee546c76632880079aba604def2d6a28'
    spec=importlib.util.spec_from_file_location('passive_review_archive',adapter_path)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    pointer_path=data/'Seals/passive-transfer-full-9db86b41-01-figures-03/pointer.archive.json'
    adapter.verify(argparse.Namespace(data_root=data,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
        verify_pointer=pointer_path,maximum_bytes=8*1024**3,maximum_files=20000))
    pointer=json.loads(pointer_path.read_bytes())
    assert pointer['manifest']['sha256']=='347915733da6617d697fcd6546c9dfacf7f3dac0c2cdb78e305c10f8d6b4a8e4'
    folder=data/pointer['attempt_relative'];figure=json.loads((folder/'result.json').read_bytes())
    assert figure['analysis_complete'] is True and figure['model_executed'] is False
    assert figure['producer_sha256']=='eec711e48dd99afc8336f357e2050ee35a8968d4dbd8c357921c1f09ad985903'
    assert figure['input_manifest_sha256']=='5f94ec5961b14fa431b4857f382050c96ca885d126daf4be6df872b0b803295b'
    assert figure['analysis_manifest_sha256']=='78f5cf62f3a43cbcaaa2a847b5059ba6c9e246af4ed9df3e7157deb5581630a0'
    png=sorted((r for r in figure['files'] if r['name'].endswith('.png')),key=lambda r:r['name'])
    expected=sorted(cap+'_'+stem+'.png' for cap in ('c1000pf','c25pf')
        for stem in ('lengths1-16_full','lengths1-16_zoom','lengths32-512_full','lengths32-512_zoom','measured_map'))
    assert [r['name'] for r in png]==expected
    preview=control/'passive-transfer-visual-preview-03'
    previews={r['name']:r for r in json.loads((preview/'previews.json').read_bytes())['records']}
    for record in png:
        assert hashlib.sha256((folder/record['name']).read_bytes()).hexdigest()==record['sha256']==previews[record['name']]['source_sha256']
    geometry=figure['legend_geometry_checks']
    assert len(geometry)==10 and all(r['overlap_free'] is True for r in geometry)
    assert sum(r['legends'] for r in geometry)==160
    bounds=json.loads((preview/'pixel-bounds.json').read_bytes())
    assert len(bounds)==10 and {r['name'] for r in bounds}==set(expected)
    assert all(r['nonwhite_bbox'][0]>0 and r['nonwhite_bbox'][1]>0 and
        r['nonwhite_bbox'][2]<r['size'][0] and r['nonwhite_bbox'][3]<r['size'][1] for r in bounds)
    result={'kind':'passive_transfer_actual_png_review','schema_version':1,'visual_review_complete':True,
        'decision':'accepted','reviewer':'Codex visual inspection','model_executed':False,
        'figure_manifest_sha256':pointer['manifest']['sha256'],'native_manifest_sha256':figure['input_manifest_sha256'],
        'analysis_manifest_sha256':figure['analysis_manifest_sha256'],
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'review_method':'Each of ten complete actual PNGs viewed through source-hash-bound previews; two late-peak details additionally viewed at original resolution.',
        'detail_images':['c1000pf_lengths32-512_full.png: L=128 positive scale','c25pf_lengths32-512_zoom.png: L=512 positive scale'],
        'reviewed_png':png,'automated_legend_checks':geometry,
        'observations':['Full and zoom views retain actual source and silent outputs.',
            'Four soma channels and raw/decision LT signals remain separately labelled.',
            'Common and individual positive scales are explicit; late peaks are not hidden by legends.',
            'Clipped C=1000 pF L=256/512 remain visible and excluded from measured delay maps.',
            'Maps show measured points without interpolation and preserve the short-path tolerances.'],
        'limitations':['This accepts the M=1 passive characterization figures, not all P3 pairs or P4 training.',
            'Visual inspection does not replace the independent primary-data audit.']}
    output=control/'passive-transfer-figure-review-03.json'
    with output.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'accepted_png':len(png),'legend_checks':160,'review_sha256':hashlib.sha256(output.read_bytes()).hexdigest()}))


if __name__=='__main__':main()

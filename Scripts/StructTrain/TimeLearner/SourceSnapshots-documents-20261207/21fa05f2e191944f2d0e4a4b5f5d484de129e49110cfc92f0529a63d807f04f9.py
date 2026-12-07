from pathlib import Path
from html.parser import HTMLParser
import datetime,hashlib,json,shutil,struct,sys,os

def verify(group):
    figures=group/'scientific-figures'
    manifest=json.loads((figures/'manifest.json').read_bytes())
    assert len(manifest['figures'])==16
    source=json.loads((group/'primary-source-bindings.json').read_bytes())
    bindings={row['case']+'/'+str(row['index']):row for row in source['source_bindings']}
    reviewed=[]
    images=0
    for row in manifest['figures']:
        observation=json.loads((group/row['source_observation']['path']).read_bytes())
        assert row['frequency_hz']==observation['frequency_hz']==2000
        assert row['soma_count']==1 and all(len(s['soma'])==1 for s in observation['samples'])
        assert observation['complete']and observation['valid']and not observation['censored']
        assert row['relative_spike_times']==[t-observation['stimulus_onset']for t in observation['spike_times']]
        assert row['relative_stimulus_times']==[t-observation['stimulus_onset']for t in observation['stimulus_times']]
        values=[s['soma'][0]for s in observation['samples']]
        peak=observation['samples'][values.index(max(values))]
        assert row['recorded_soma_maximum_times']==[peak['time']-observation['stimulus_onset']]
        for record in row['files']+row['positive_full_view']['files']:
            path=figures/record['name'];raw=path.read_bytes()
            assert len(raw)==record['bytes']and hashlib.sha256(raw).hexdigest()==record['sha256']
            images+=1
            if path.suffix=='.png':
                width,height=struct.unpack('>II',raw[16:24]);assert width>=1200 and height>=500
                reviewed.append(dict(relative_path=path.relative_to(group).as_posix(),bytes=len(raw),sha256=record['sha256'],width=width,height=height))
    assert images==64 and len(reviewed)==32
    class Page(HTMLParser):
        def __init__(self):super().__init__();self.count={};self.links=[];self.ids=[]
        def handle_starttag(self,tag,attrs):
            self.count[tag]=self.count.get(tag,0)+1;attrs=dict(attrs)
            if 'id'in attrs:self.ids.append(attrs['id'])
            if 'href'in attrs:self.links.append(attrs['href'])
    parser=Page();page=(figures/'index.html').read_text(encoding='utf-8');parser.feed(page)
    assert parser.count['figure']==parser.count['figcaption']==parser.count['section']==16
    assert len(parser.ids)==len(set(parser.ids))==16
    for link in parser.links:
        if link.startswith('#'):assert link[1:]in parser.ids
        else:assert(figures/link).resolve().is_relative_to(group.resolve())and(figures/link).is_file(),link
    assert page.count('Источник измерений')==16
    detail=json.loads((group/'timing-detail-v2/manifest.json').read_bytes())
    for record in detail['files']:
        path=group/'timing-detail-v2'/record['name'];raw=path.read_bytes();assert len(raw)==record['bytes']and hashlib.sha256(raw).hexdigest()==record['sha256']
        if path.suffix=='.png':
            width,height=struct.unpack('>II',raw[16:24]);assert width>=2000 and height>=1900;reviewed.append(dict(relative_path=path.relative_to(group).as_posix(),bytes=len(raw),sha256=record['sha256'],width=width,height=height))
    assert len(reviewed)==33
    assert abs(detail['actual_target_spikes_from_first_ms']['reset'][0]-483.5)<1e-9
    assert all(abs(a-b)<1e-9 for a,b in zip(detail['actual_target_spikes_from_first_ms']['preserve'],[242,483.5]))
    record=dict(kind='timelearner_Branch32_r3_short_scientific_visual_review',schema_version=1,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),reviewed_PNG=33,reviewed=reviewed,standard_PNG=32,detail_PNG=1,source_observations=16,all66_PNG_and_SVG_hashes_verified=True,actual_input_output_times_and_complete_windows_checked=True,negative_recharge_and_positive_full_time_views_reviewed=True,HTML_links_and16_numbered_sources_checked=True,detail_arrows_match_actual2_and3_5ms_events=True,detail_legend_and_all_axes_readable=True,full32_case_visual_review=False,new_simulation=False,scientific_verdict=None)
    output=group/'visual-review.json';assert not output.exists();output.write_text(json.dumps(record,indent=2)+'\n')
    return dict(reviewed_PNG=33,source_observations=16,all66_image_hashes_verified=True,full32_case_visual_review=False)

if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1]))))

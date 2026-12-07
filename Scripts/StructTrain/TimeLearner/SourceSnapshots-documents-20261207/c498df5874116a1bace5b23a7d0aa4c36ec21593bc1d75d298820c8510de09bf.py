from pathlib import Path
import json, hashlib, zipfile
ROOT=Path(__file__).resolve().parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
rec=json.loads((ROOT/'sources'/'uml-label-clarification.json').read_text(encoding='utf-8'))
manifest=json.loads((ROOT/'build-manifest.json').read_text(encoding='utf-8'))
new=(ROOT/'figures'/'implementation-classes.png').read_bytes()
checks=[]
for report in manifest['reports']:
    doc=Path(report['document'])
    original=doc.read_bytes()
    assert sha(original)==report['sha256']
    with zipfile.ZipFile(doc) as src:
        entries=[(x,src.read(x.filename)) for x in src.infolist()]
    matches=[x.filename for x,b in entries if x.filename.startswith('word/media/') and sha(b)==rec['old_png_sha256']]
    assert len(matches)==1
    tmp=doc.with_suffix('.new.docx')
    with zipfile.ZipFile(tmp,'w') as dst:
        for x,b in entries:dst.writestr(x,new if x.filename==matches[0] else b)
    with zipfile.ZipFile(tmp) as check:
        assert all(check.read(x.filename)==b for x,b in entries if x.filename!=matches[0])
    tmp.replace(doc)
    checks.append(dict(topology=report['topology'],prior_docx_sha256=report['sha256'],new_docx_sha256=sha(doc.read_bytes()),only_changed_zip_entry=matches[0],all_other_entries_identical=True))
    report['sha256']=sha(doc.read_bytes());report['bytes']=doc.stat().st_size
    report['render_directory']=str(ROOT/'qa'/('pages-'+report['topology'].lower()+'-'+report['sha256'][:12]))
    for fig in report['figures']:
        if Path(fig['file']).name=='implementation-classes.png':fig['sha256']=sha(new)
manifest['render_and_visual_QA_complete']=False
(ROOT/'build-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
rec['document_media_replacements']=checks
(ROOT/'sources'/'uml-label-clarification.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf-8')
provenance=json.loads((ROOT/'sources'/'figure-provenance.json').read_text(encoding='utf-8'))
for fig in provenance:
    if Path(fig['file']).name=='implementation-classes.png':
        fig['source_png_sha256']=fig['sha256'];fig['sha256']=sha(new);fig['bytes']=len(new);fig['local_label_clarification']='uml-label-clarification.json'
(ROOT/'sources'/'figure-provenance.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(checks,ensure_ascii=False))

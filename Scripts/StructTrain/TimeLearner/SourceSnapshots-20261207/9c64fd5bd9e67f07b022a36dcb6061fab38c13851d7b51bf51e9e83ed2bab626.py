from pathlib import Path,PurePosixPath
import json,hashlib,subprocess,tarfile,io,os,shutil,sys,datetime
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');V=R/'Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7';A=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-02-revision7-authoring-a1');B=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-05-revision7-authoring-a2');D=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-05-revision7-final-r1');T=Path(os.environ['TEMP']).resolve()
sys.path.insert(0,str(R));from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
assert not D.exists();D.mkdir()
head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();assert head=='45abed2540c3435cfe811a6b7f612a15b38715e1'
qa=json.loads((V/'authoring-status-r6e-20261205.json').read_bytes());assert qa['all_pages_visually_reviewed'] and qa['current_total_pages']==148 and qa['scientific_text_review_complete']
def copy(p,relative):
    raw=Path(p).read_bytes();out=D/relative;out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('xb')as f:f.write(raw)
    assert out.read_bytes()==raw
    return dict(path=relative,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
documents=[]
for z in qa['topologies']:
    t=z['topology'];doc=copy(z['DOCX']['path'],'docx/TimeLearner'+t+'Algorithms.ru.docx');pdf=copy(z['PDF']['path'],'pdf/TimeLearner'+t+'Algorithms.ru.pdf');assert doc['sha256']==z['DOCX']['sha256'] and pdf['sha256']==z['PDF']['sha256']
    documents.append(dict(topology=t,DOCX=doc,PDF=pdf,pages=z['pages'],numbered_equations=15,figures=z['figures']))
paths=['Scripts/StructTrain/TimeLearner','Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7','Docs/ScientificReportRules.ru.md','Docs/StructTrain/TimeLearner/ScientificReportRules.ru.md','AGENTS.md']
raw=subprocess.check_output(['git','-C',str(R),'archive','--format=tar',head,'--',*paths])
with tarfile.open(fileobj=io.BytesIO(raw),mode='r:')as archive:
    for member in archive.getmembers():
        path=PurePosixPath(member.name);assert not path.is_absolute()and all(s not in ['.','..']for s in path.parts)
        if member.isdir():continue
        assert member.isfile()and member.size<16*1024**2
        blob=archive.extractfile(member).read();out=D/'source'/member.name;out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('xb')as f:f.write(blob)
figures={}
for t in ['Classic','Branch']:
    for name,z in json.loads((V/f'figures-{t}.json').read_bytes())['figures'].items():
        record=z['file'];figures.setdefault(record['path'],record)
for path,z in figures.items():
    card=copy(A/path,'assets/'+path);assert card['bytes']==z['bytes']and card['sha256']==z['sha256']
    svg=(A/path).with_suffix('.svg')
    if svg.exists():copy(svg,'assets/'+str(PurePosixPath(path).with_suffix('.svg')))
for p in (A/'primary').iterdir():
    assert p.is_file()and p.suffix=='.json';copy(p,'inputs/primary/'+p.name)
for name in ['classic-rs-sources.json','branch-rs-sources.json','classic-rs-figures-source.json','classic-rs-thresholds.json']:
    copy(A/name,'inputs/'+name)
for p in (A/'measured-refinement-r3').iterdir():
    if p.suffix in ['.dot','.json','.svg']:copy(p,'inputs/measured-refinement/'+p.name)
for name in ['tl-prepare-v7-recipes-20261202.py','tl-build-local-v7-LT-figures-20261201.py','tl-add-Ns-illustrations-v7-20261202.py','tl-refresh-v7-fields-20261202.py','tl_render_v7_math_family_r6e_20261205.py']:
    copy(T/name,'authoring/'+name)
for p in sorted(T.glob('tl-v7-final-r6e-manual-page-batch-20261205-*.json')):copy(p,'QA/'+p.name)
copy(T/'tl-v7-final-r6e-QA-complete-20261205.json','QA/final-page-coverage.json')
for z in qa['topologies']:
    out=B/('render-'+z['topology'].lower()+'-r6e');copy(out/'render-manifest.json','QA/'+z['topology']+'-render-manifest.json')
    copy(B/('draft-'+z['topology'].lower()+'-r6e')/'build-manifest.json','QA/'+z['topology']+'-build-manifest.json')
readme='''TimeLearner, scientific algorithm descriptions, edition7, final r1.

Source root: HEAD_MARKER. PulseLib70198e9f477c8ca178d2d496da3ba71e240f6556,
Rdk33e9b664306b49ad93d2fd7886c249f1026407fa. These are authoring/current
implementation versions; historical experiment versions remain in each source.

Final DOCX files are in docx/, reading copies are in pdf/. All148 final pages
were visually reviewed or credited by exact complete PNG SHA256 equality to
an actually reviewed page. QA records preserve the route for every page.
The148 page PNGs are disposable render cache and are not duplicated here.

The complete Word build inputs are in source/ and assets/. Use the configured
bundled Python (python-docx1.2.0, Pillow13.0.0, lxml6.1.1), execute the builder
as Scripts.StructTrain.TimeLearner.publications.build_algorithm_docx_v7 from
source/, pass the topology recipe, --asset-root ../assets and a fresh external
--output directory. Retained LO field-refresh code and the actual render
manifests specify how the editable contents and PDF were produced.

Every referenced raster input is included byte-for-byte; available companion
SVGs and the newly maintained measured-search DOT sources are included.
The16 retained plotting observation inputs are in inputs/primary. Ns and older
experimental primary archives, models and producer receipts remain in the
exact content references listed in the bibliographic source catalogue; they
are not replaced by the raster input or inferred from a scientific caption.
Historical authoring controls retain their original paths and context;
the declared Word rebuild uses the packaged relative recipe/assets paths.

Build-time recipes/manifests say released=false because generators do not
self-approve a scientific release. Final publication is a separate verified
external catalogue. This package does not claim whole-plan completion.
'''.replace('HEAD_MARKER',head)
(D/'README.txt').write_text(readme,'utf8')
inventory={p.relative_to(D).as_posix():dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for p in D.rglob('*')if p.is_file()}
record=dict(kind='timelearner_algorithm_scientific_DOCX_v7_final_reproduction_inputs',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_root=head,source_catalogue_commit='8cfd89211ebdfaab2fb41f074057780ac9d5e6bd',documents=documents,files=inventory,figure_input_files=len(figures),primary_observation_inputs=16,expanded_bytes=sum(z['bytes']for z in inventory.values()),all148_pages_visually_reviewed=True,all_scientific_waveform_inputs_unchanged=True,source_and_document_QA_complete=True,new_Native_calls=0,new_scientific_results=False,released=False,whole_plan_complete=False)
write_json_record(D/'package-inventory.json',record,output_root=D)
target=D.parent/'TimeLearner-Algorithms-v7-final-r1-20261205.tar.xz';assert not target.exists()
with tarfile.open(target,'x:xz',preset=3)as archive:
    for p in sorted(D.rglob('*')):
        if p.is_file():archive.add(p,arcname=p.relative_to(D).as_posix(),recursive=False)
receipt=dict(kind='timelearner_algorithm_v7_local_package_prepared',schema_version=1,directory=str(D),archive=dict(path=str(target),bytes=target.stat().st_size,sha256=hashlib.sha256(target.read_bytes()).hexdigest()),expanded_bytes=record['expanded_bytes'],members=len(inventory)+1,source_root=head,documents=documents,remote_publication_performed=False)
write_json_record(T/'tl-v7-final-r1-package-prepared-20261205.json',receipt,output_root=T)
print(json.dumps({k:receipt[k]for k in ['archive','expanded_bytes','members','source_root']},ensure_ascii=False))

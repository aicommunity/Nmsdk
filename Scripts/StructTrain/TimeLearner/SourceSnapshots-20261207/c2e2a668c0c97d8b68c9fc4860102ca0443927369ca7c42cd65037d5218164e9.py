from pathlib import Path
import os,json,re,hashlib,copy,subprocess
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7';T=Path(os.environ['TEMP']).resolve();notes=[]
def record(p):raw=p.read_bytes().replace(b'\r\n',b'\n');return dict(path=p.relative_to(R).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),text_newlines='LF')
def put(p,v):p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode())
recipes={k:json.loads((D/('recipe-'+k+'.json')).read_bytes())for k in('Classic','Branch')};paths={R/c['file']['path']for q in recipes.values()for c in q['chapters']};changes=[]
for p in sorted(paths):
 old=subprocess.check_output(['git','-C',str(R),'show','HEAD:'+p.relative_to(R).as_posix()]).decode('utf8').replace('\r\n','\n');new,n=re.subn(r'\[(\d+)\]',lambda m:'{source:'+m.group(1)+'}',old)
 assert re.sub(r'\{source:(\d+)\}',r'[\1]',new)==old
 assert p.read_text('utf8')in(old,new)
 if n:changes.append((p,old,new,n))
assert sum(c[3]for c in changes)==21 and len(changes)==5
for p,old,new,n in changes:
 p.write_bytes(new.encode());notes.append(dict(path=p.relative_to(R).as_posix(),explicit_citation_markers=n,all_non_citation_text_unchanged=True,previous_LF_sha256=hashlib.sha256(old.encode()).hexdigest(),current=record(p)))
source=json.loads((D/'BibliographicSources-20261205.json').read_bytes());commit=json.loads((T/'tl-v7-bibliography-source-catalogue-commit-20261205.json').read_bytes())['commit'];caturl='https://github.com/aicommunity/Nmsdk/blob/'+commit+'/Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7/BibliographicSources-20261205.ru.md';bib=[]
for row in source['source_groups']:
 i=row['source_id']
 if i in(1,2):
  loc=row['locators'][0];name='Nmsdk-PulseLib'if i==1 else'Rdk';description=('исходный код структурно-параметрического обучения'if i==1 else'исходный код вычислительного цикла компонентов и хранилища образов');url=loc['origin'].removesuffix('.git')+'/tree/'+loc['commit']+('/Core'if i==1 else'/Core/Engine');entry=name+' : '+description+'. — Снимок Git '+loc['commit']+'. — URL: '+url+' (дата обращения: 05.12.2026). — Электронная программа : электронная.'
 else:entry=row['title']+' : каталог материалов // Каталог источников научных описаний TimeLearner. — 2026. — Разд. '+str(i)+'. — URL: '+caturl+'#source-'+str(i)+' (дата обращения: 05.12.2026). — Доступ к первичным данным: локальная сеть проекта. — Текст : электронный.'
 bib.append(entry)
oldprofile=R/recipes['Classic']['format_profile']['path'];original=json.loads(oldprofile.read_bytes());profile={k:copy.deepcopy(original[k])for k in ['kind','schema_version','applies_to','standards','page','body','headings','page_numbers','figures','equations','tables']if k in original}
profile.update(prepared_at='2026-12-05',edition=7,status='scoped_requirements_applied_candidate_not_yet_released',previous_format_profile=record(oldprofile),administrative_scope='Тематические научные описания; реквизиты зарегистрированного отчёта НИР, сведения об организации и подписи не вымышляются.',bibliography=dict(source_ids='stable technical identifiers',presentation_numbers='first appearance separately per document',body_references='square brackets',list_label='Arabic number followed by full stop',first_line_indent_mm=original['body']['first_line_indent_mm'],uncited_source_groups_not_listed=True,report_clause='ГОСТ7.32-2017:5.10.2,6.16'),standards_compliance_accepted=False,scientific_acceptance=False,final_visual_acceptance=False)
for standard in profile['standards']:
 if standard['designation']=='ГОСТ Р 7.0.100-2018':standard.update(applicable_clauses_reviewed=['1','5.10.4.8','5.10.4.9','5.10.8.10','7.6.7.1','7.6.7.2','7.6.7.3'],full_text_review_complete=False,source_text='https://library.istu.edu/content/gost-r-7-0-100-2018.pdf')
put(D/'gost-profile-20261205.json',profile)
for top,q in recipes.items():
 q.update(citation_syntax='source_tokens_v1',bibliography_catalogue=record(D/'BibliographicSources-20261205.json'),bibliography=bib,format_profile=record(D/'gost-profile-20261205.json'))
 for chapter in q['chapters']:chapter['file']=record(R/chapter['file']['path'])
 put(D/('recipe-'+top+'.json'),q)
review=dict(kind='timelearner_algorithm_reports_scoped_bibliography_review',schema_version=1,date='2026-12-05',source_catalogue_commit=commit,source_groups=9,source_locators=31,all_source_locators_verified_from_exact_Git_blobs=True,analytical_notes_retained_in_catalogue=True,current_code_PulseLib='70198e9f477c8ca178d2d496da3ba71e240f6556',current_code_Rdk='33e9b664306b49ad93d2fd7886c249f1026407fa',previous_experiment_versions_not_reassigned=True,source_marker_migration=notes,total_explicit_markers=21,scientific_array_literals_not_transformed=True,format_rules=[dict(standard='ГОСТ7.32-2017',source='https://iriran.ru/sites/default/files/gost_7.32-2017.pdf',clauses=['5.10.2','6.16'],PDF_page_1_based=17,meaning='First appearance order, Arabic number with full stop and paragraph indentation in source list; square brackets in body.'),dict(standard='ГОСТ Р7.0.100-2018',source='https://library.istu.edu/content/gost-r-7-0-100-2018.pdf',clauses=['1','5.10.4.8','5.10.4.9','5.10.8.10','7.6.7.1','7.6.7.2','7.6.7.3'],PDF_pages_1_based=[2,45,49,70],meaning='Resource type, specific location and access date; local data access distinguished from publicly accessible text/code location.',all81pages_read=False)],correction_review='../GostCorrectionReview-20261122.json',nine_resource_descriptions_updated=True,document_build_and_visual_acceptance_pending=True,whole_scientific_content_acceptance=False,released=False)
put(D/'BibliographyReview-20261205.json',review)
print('Updated two recipes; explicit21 references; new profile; previous editions unchanged')

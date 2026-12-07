from pathlib import Path, PurePosixPath
import ast, hashlib, json, os, posixpath, re, subprocess
from urllib.parse import unquote

T=Path(os.environ['TEMP'])
R=Path('E:/Science-Repo/nmsdk-final-script-retirement-20261205')
B=Path('E:/Science-Repo/nmsdk-bin-final-script-retirement-20261205')
ROOT='d731b0eadcf7701db59cb32f7649bcafe8fa30d2'
BIN='20c044f86286f101f344d3c42b78b6558f105508'
MOVE='31a2fa5520c7b37858e1a25e10bbded9781359e4'
selected=json.loads((T/'tl-final-four-tree-related-script-inventory-20261205.json').read_bytes())['selected']
assert len(selected)==63
moves={
 'Configs/SpikeSamples/StructTrain/scripts/selectivity_metrics.py':'Scripts/StructTrain/TimeLearner/legacy_selectivity_metrics.py',
 'Configs/SpikeSamples/StructTrain/scripts/tests/test_observation_contract.py':'Scripts/StructTrain/TimeLearner/tests/test_legacy_selectivity_metrics.py',
 'Configs/SpikeSamples/StructTrain/_repro/NNeuronTrainingReplay/evaluate_iris_classifier_output.py':'Scripts/StructTrain/Classifier/iris_replay.py',
}
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.PIPE)
def sha(raw):return hashlib.sha256(raw).hexdigest()
manifest_path=R/'Docs/StructTrain/TimeLearner/script_migration.json'
manifest=json.loads(manifest_path.read_bytes());assert len(manifest['retired_files'])==396 and len(manifest['moved_files'])==4
records=[]
for row in selected:
 name=row['repository'];repo,rev=(R,ROOT)if name=='root'else(B,BIN)
 assert name in ('root','Bin')
 p=row['path'];raw=git(repo,'show',rev+':'+p)
 assert len(raw)==row['bytes'] and sha(raw)==row['sha256']
 assert git(repo,'rev-parse',rev+':'+p).decode().strip()==row['blob_sha1']
 source=(repo/p).resolve(strict=True);assert source.is_relative_to(repo.resolve()) and not source.is_symlink()
 assert source.read_bytes().replace(b'\r\n',b'\n')==raw.replace(b'\r\n',b'\n')
 replacement=moves.get(p)
 record=dict(repository=name,old_path=p,action='moved_to_root'if replacement else'retired_historical',
  archive_commit=rev,blob_sha1=row['blob_sha1'],content_sha256=sha(raw),bytes=len(raw),
  archive_url='https://github.com/aicommunity/'+('Nmsdk'if name=='root'else'Nmsdk-Bin')+'/blob/'+rev+'/'+p,
  retrieval_command=['git','show',rev+':'+p],replacement=replacement,
  reason=('Reusable reader/test moved to the appropriate root package; exact-byte mechanical commit precedes import/explicit-path adjustments.'if replacement else
          'Historical generated launcher or campaign-specific runner/analysis dependency cluster; no current outside executable callers found in the reviewed four Git trees. Production execution uses the root package.'),
  original_results='preserved; archive_commit is a retrieval snapshot, not an assertion about original execution code')
 if replacement:record['mechanical_root_commit']=MOVE
 manifest['moved_files'if replacement else'retired_files'].append(record);records.append(record)
 source.unlink()
assert len(manifest['retired_files'])==456 and len(manifest['moved_files'])==7
manifest['scope']+='; final63 reviewed files:60 historical sources retired and3 reusable sources moved, including CSV schema1–4 reader with its8 regression tests and generic Iris replay. Root generated launchers are covered. Final global migration and runtime acceptance remain explicit separate requirements.'
manifest['not_completed']=['Remote acceptance of final463-record production history CLI and moved active tools is pending.','Final four-tree inventory classification, current CLI/documentation closure and whole stage9 acceptance remain pending.']
manifest_path.write_bytes((json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode())

# Only text documentation links and explicit historical-use notices are changed.
# Numeric tables, JSON provenance, configurations and original checksums stay intact.
docs=set()
for line in (T/'tl-final57-script-document-and-config-references-20261205.txt').read_text('utf8').splitlines():
 m=re.match(r'^[0-9a-f]{40}:(.*?):\d+:',line)
 if m and m[1].lower().endswith('.md'):docs.add(m[1])
assert len(docs)<160
subprocess.run(['git','-C',str(B),'sparse-checkout','add','--stdin'],input=''.join('/'+p+'\n'for p in sorted(docs)).encode(),check=True,capture_output=True)
selected_bin={r['old_path']:r for r in records if r['repository']=='Bin'}
note=('> Обновление05.12.2026: команды исторических кампаний ниже сохранены как описание исходного протокола. '
      'Удалённые исполняемые исходники доступны в Git Bin `'+BIN+'` по прежним путям; это снимок для извлечения, а не утверждение о коде конкретного прогона. '
      'Новые TimeLearner-опыты запускаются из корневого `Scripts/StructTrain/TimeLearner`. Исходные результаты и числовые таблицы не пересчитаны.\n\n')
changed=[];links=0
iris_readme='Configs/SpikeSamples/Classifier/SpikeIrisClassifier/README.md'
for path in sorted(docs):
 original=git(B,'show',BIN+':'+path).decode('utf8');text=original
 def replace_link(m):
  global links
  target=m[2];clean=unquote(target.strip('<>')).split('#',1)[0]
  if re.match(r'^[a-zA-Z]+:',clean):return m[0]
  full=posixpath.normpath(posixpath.join(posixpath.dirname(path),clean))
  row=selected_bin.get(full)
  if row is None:return m[0]
  url=row['archive_url']
  if path==iris_readme and full in moves:url='https://github.com/aicommunity/Nmsdk/blob/'+MOVE+'/'+moves[full]
  links+=1;return '['+m[1]+']('+url+')'
 text=re.sub(r'\[([^\]\n]+)\]\(([^)\n]+)\)',replace_link,text)
 if path==iris_readme:
  old='и его manifest; многобитные ответы считаются неоднозначными'
  assert old in text
  text=text.replace(old,'в корневом пакете `Scripts.StructTrain.Classifier.iris_replay` с явными `--project-dir` и `--manifest`; многобитные ответы считаются неоднозначными. Manifest остаётся в `Bin/Configs/SpikeSamples/StructTrain/_repro/NNeuronTrainingReplay/iris_test_manifest.csv`. Запускать модуль из корня репозитория; путь к каталогу конкретного replay задавать явно')
 else:text=note+text
 if text!=original:
  (B/path).write_bytes(text.encode('utf8'));changed.append(path)

review=dict(kind='timelearner_final63_script_source_review',schema_version=1,
 source_commits=dict(root=ROOT,Bin=BIN,PulseLib='025652b1fbe94094edd2a44328c46ed02aeac9b9',Rdk='33e9b664306b49ad93d2fd7886c249f1026407fa'),
 selected_files=63,retired=60,moved=3,total_migration_records=463,
 source_bytes=sum(r['bytes']for r in records),python_AST_parsed=59,other_sources_read=4,
 source_review='Every selected source read; imports/definitions/literal paths and four-tree literal executable consumers reviewed.33 Bin code references stay inside the removed cluster; no outside literal code/build consumer found. External dynamic callers are not excluded by this check.',
 active_tools=[dict(old_path=k,replacement=v,mechanical_commit=MOVE)for k,v in moves.items()],
 Bin_markdown_documents_updated=len(changed),Bin_relative_links_changed=links,
 root_generated_launchers=6,original_JSON_provenance_modified=False,
 historical_scripts_executed=False,new_model_execution=False,whole_migration_attested=False,
 runtime_equivalence_attested=False,remote_acceptance='pending',scientific_verdict=None)
(R/'Docs/StructTrain/TimeLearner/Final63ScriptSourceReview-20261205.json').write_bytes((json.dumps(review,ensure_ascii=False,indent=2)+'\n').encode())
(T/'tl-final63-script-migration-edits-20261205.json').write_text(json.dumps(dict(review=review,changed_Bin_docs=changed,records=records),ensure_ascii=False,indent=2),'utf8')
print(json.dumps(review,ensure_ascii=False))

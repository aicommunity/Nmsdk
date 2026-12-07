from pathlib import Path
import os,sys,json,subprocess,hashlib,ast,re
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
v=json.loads((T/'tl-final-four-tree-related-script-inventory-20261205.json').read_bytes())
selected={(x['repository'],x['path']) for x in v['selected']}
rows=[x for x in v['all_candidate_scripts'] if (x['repository'],x['path']) not in selected]
sources={x['repository']:Path(x['path']) for x in v['sources']}
def blob(repo,sha):return subprocess.check_output(['git','-C',str(sources[repo]),'cat-file','blob',sha],stderr=subprocess.PIPE)
report=[]
for row in rows:
    raw=blob(row['repository'],row['blob_sha1'])
    assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']
    try:text=raw.decode('utf8')
    except UnicodeDecodeError:text=raw.decode('cp1251')
    entry=dict(row)
    entry['source_header']='\n'.join(text.splitlines()[:9])[:1500]
    if Path(row['path']).suffix=='.py':
        tree=ast.parse(text,filename=row['path'])
        entry['docstring']=ast.get_docstring(tree)
        entry['functions']=[n.name for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
        entry['imports']=[n.module or '' for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)] + [a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names]
        calls=[]
        for n in ast.walk(tree):
            if isinstance(n,ast.Call):
                try:c=ast.unparse(n.func)
                except ValueError:continue
                if any(x in c.lower() for x in ('open','write','run','popen','copy','unlink','parse','glob','rglob')):
                    calls.append(c)
        entry['effects_call_names']=sorted(set(calls))
    elif row['repository']!='Rdk':entry['nonpython_source']=text
    report.append(entry)
(T/'tl-generic-script-source-role-review-20261205.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
for row in report:
    if row['repository']=='Rdk':continue
    print(row['repository'],row['path'])
    if 'functions' in row:
        print('  ',(row.get('docstring') or row['source_header']).replace('\n',' ')[:200],'; functions=',','.join(row['functions'])[:350],'; effects=',','.join(row['effects_call_names'])[:240])
    else:print(row['nonpython_source'][:450].replace('\n',' | '))
print('Full235 candidate bytes rehashed; Python AST inspected, no execution; remaining source snippets in saved review.')

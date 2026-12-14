"""Replay three-way line merges of the 23 files not inherited intact from either parent."""
from parallel_parents import read,git,write,lab,sp,hashlib,Counter,defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import re

def replay():
    bases=defaultdict(list)
    for r in read('Parent-Comparison'):
        bases[r['repository'],r['commit'],r['path']].append(r)
    results=[];focus=[];test_files=set()
    with TemporaryDirectory(dir=lab.parent) as tmp:
        for row in read('Merge-Lines'):
            repo,commit,path=(row[q] for q in ['repository','commit','path'])
            parents=sorted(bases[repo,commit,path],key=lambda r:int(r['parent_index']))
            assert len(parents)==2 and all(p['same']=='False' for p in parents)
            a,b=[r['parent'] for r in parents]
            fork,=git(lab/(repo+'.git'),'merge-base','--all',a,b).splitlines()
            def get(rev,src=path):
                return sp.check_output(['git','--no-optional-locks','--no-lazy-fetch','-C',str(lab/(repo+'.git')),'show',rev+':'+src])
            blobs=[get(rev) for rev in [a,fork,b,commit]]
            for i,buf in enumerate(blobs[:3]):(Path(tmp)/str(i)).write_bytes(buf)
            args=['git','merge-file','-p','--diff3','0','1','2']
            run=sp.run(args,cwd=tmp,capture_output=True)
            assert run.returncode in (0,1,2,3,4),run.stderr
            merged=run.stdout
            final=blobs[-1]
            same=merged==final
            count=run.returncode
            captures=[]
            if count:
                pattern=rb'^<<<<<<< 0\r?\n(.*?)^\|\|\|\|\|\|\| 1\r?\n(.*?)^=======\r?\n(.*?)^>>>>>>> 2\r?\n'
                conflicts=list(re.finditer(pattern,merged,re.M|re.S))
                assert len(conflicts)==count,(commit,len(conflicts),count)
                assert count==1
                conflict,=conflicts
                before,after=merged[:conflict.start()],merged[conflict.end():]
                assert final.startswith(before) and final.endswith(after)
                choice=final[len(before):len(final)-len(after)]
                def condensed(raw):return ' | '.join(line.strip() for line in raw.decode('utf-8',errors='replace').splitlines() if line.strip())
                captures=[condensed(buf) for buf in [*conflict.groups(),choice]]
                focus.append([repo,commit,path,before.count(b'\n')+1,*captures])
            changes=[]
            for rev in (a,b):
                diff=git(lab/(repo+'.git'),'diff','--no-ext-diff','-U0',rev,commit,'--',path)
                changes+=[s[1:].strip() for s in diff.splitlines() if s[:1] in ('+','-') and not s.startswith(('+++','---'))]
            tests=sorted(set(x for s in changes for x in re.findall(r'\bTest_\w+\.cpp\b',s)))
            for t in tests:test_files.add((repo,commit,t))
            results.append([repo,commit,path,a,fork,b,count,same,hashlib.sha256(final).hexdigest(),
                            ' '.join(tests),len(changes)])
            if not count:
                assert same
                kind='identical'
            elif captures[0].startswith('--gtest_filter=-'):
                def filters(text):
                    assert text.startswith('--gtest_filter=-') and text.endswith(')')
                    return text[len('--gtest_filter=-'):-1].split(':')
                first,initial,second,union=map(filters,captures)
                assert first[:len(initial)]==second[:len(initial)]==initial
                assert union==first+second[len(initial):] and len(set(union))==len(union)
                assert len(union)=={'df505ffc33':7,'af33139ebd':6}[commit[:10]]
                kind='negative filter union'
            else:
                assert not captures[1] and captures[3]==captures[0]+' | '+captures[2]
                assert all(captures[i].startswith('Test_PulseLib_') for i in [0,2])
                kind='ordered source list'
            if repo=='Rdk':note='Обозначения состояния потока и ожидание по команде паузы. Проверка контроллера в Calculation-Completion.csv.'
            elif path.endswith('main.cpp'):note='Пути включения, справка и ключи TimeLearner. Автовыход и ожидание канала в этом слиянии не редактировались.'
            elif kind=='negative filter union':note=f'Число исключённых групп в обычном запуске CTest равно {len(union)}. Остались в отдельной программе, включая пассивный перенос и размещение участков тела.'
            elif kind=='ordered source list':note='Обе регистрации оставлены в порядке двух родителей. Порядок вычисления модели не задан списком тестов.'
            else:note='Совпадает с результатом трёхстороннего объединения списка и настроек тестов.'
            results[-1].extend([kind,note])
    assert len(results)==23 and len(focus)==10
    write('Merge-Order','repository commit path first base second conflicts byte_match result_sha256 test_mentions changed_lines resolution decision',results)
    write('Merge-Conflicts','repository commit path line first base second chosen',focus)
    print(Counter(r[-2] for r in results),len(set(r[8] for r in results)),'unique files')
    return results,focus,test_files

if __name__=='__main__':replay()

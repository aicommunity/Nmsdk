"""Trace secondary Nmsdk names against both sides of each non-merge edit."""
import re
from difflib import SequenceMatcher
from parallel_parents import blobs, lab, zero, read, write, Counter

tokens = {
    'gui': rb'EducationTest|NMSDK_EDUCATION_TEST|(?<!\w)Capture\.h|NArticleNeuron|Article2022',
    'numeric': rb'\b(locale|setlocale|QLocale|LC_NUMERIC|atof|strtod|from_chars|sscanf|setprecision|atoi)\b|MaxDigits|TauM',
    'control': rb'PauseChannel|IsCalcFinished|SaveModel|SaveProject|AutoSave|TimeStep',
    'runtime': rb'RuntimeCapture',
    'editor': rb'UMatrixFormDialog',
    'portable': rb'Test_Rdk_PortableXml',
    'application': rb'NeuroModeler[/\\]|add_subdirectory.*NeuroModeler',
}


def main():
    parents = {(r['commit'],r['path']): r for r in read('Parent-Comparison') if r['repository']=='Nmsdk'}
    rows = [r for r in read('Decision-Index') if r['scope'] in ('build','other-main','other-script')]
    assert len(rows)==1003 and all(r['repository']=='Nmsdk' and r['parents']=='1' for r in rows)
    data = blobs(lab/'Nmsdk.git',[parents[r['commit'],r['path']][k] for r in rows
                                  for k in ('parent_blob','result_blob')])
    output = []
    autosave = set()
    for r in rows:
        sha, path = r['commit'],r['path']
        p = parents[sha,path]
        a,b = p['parent_blob'],p['result_blob']
        kind = 'add' if a==zero else 'remove' if b==zero else 'edit'
        old,new = data[a],data[b]
        changed = []
        for op,i,j,k,l in SequenceMatcher(None,old,new,autojunk=False).get_opcodes():
            if op!='equal':
                changed.extend(old[i:j])
                changed.extend(new[k:l])
        hits = [name for name,pattern in tokens.items() if any(re.search(pattern,s,re.I) for s in changed)]
        assert not {'numeric','gui'}.intersection(hits)
        note = 'no-target-markers'
        if 'control' in hits:
            assert kind != 'edit' and path.endswith('/main.cpp')
            lines = old or new
            raw = b'\n'.join(lines)
            assert raw.count(b'.PauseChannel(')==1
            if path=='Build/CodeBlocks/Console/main.cpp':
                assert kind=='remove' and b'/*' not in raw
                assert raw.index(b'RdkApplication.StartChannel(0)') < raw.index(b'while(!RDK::GetEnvironmentLock(0)->IsCalcFinished())') < raw.index(b'RdkApplication.PauseChannel(0)')
                note = 'caller-after-finish'
            else:
                assert raw.count(b'/*')==raw.count(b'*/')==1
                assert raw.index(b'/*') < raw.index(b'AppCore.application.PauseChannel(0)') < raw.index(b'*/')
                note = 'commented-loop'
                if b'AppCore.application.SaveProject()' in raw:
                    assert raw[:raw.index(b'/*')].count(b'AppCore.application.SaveProject()')==2
                    autosave.add(a if old else b)
                    note += '-same-autosave'
        elif 'portable' in hits:
            note = 'portable-xml-test'
        elif 'runtime' in hits:
            note = 'runtime-capture'
        elif 'editor' in hits:
            note = 'matrix-editor-sources'
        elif 'application' in hits:
            note = 'application-build-path'
        output.append([sha,p['parent'],path,r['scope'],kind,a,b,len(changed),' '.join(hits),note])
    assert len(autosave)==2
    left,right = [data[h] for h in autosave]
    assert left[-557:]==right[-557:] and left[-558]!=right[-558]
    assert sum(b'AppCore.application.SaveProject()' in s for s in left[-557:])==2
    print(Counter((s[3],s[4],s[-1]) for s in output))
    write('Secondary-Nmsdk','commit parent path scope kind before after edited_lines markers finding',output)


if __name__ == '__main__':
    main()

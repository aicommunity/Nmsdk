"""Independent parent-by-parent Git diff and checks for coincident project names."""
from disputed_history import db,git,read,write,et,Path,Counter
from parallel_parents import zero

def verify():
    events=read('Disputed-Edges')
    paths=sorted({r['path'] for r in events})
    expected={(r['commit'],r['parent'],r['path'],r['from_blob'] or zero,r['to_blob'] or zero) for r in events}
    parents=git(db,'rev-list','--all','--parents').splitlines()
    # diff-tree echoes non-object input lines. Give every edge its own marker
    # because a merge may have the same diff against two different parents.
    request=[]
    for line in parents:
        commit,*prev=line.split()
        for parent in prev or ['']:
            request.extend(['edge '+commit+' '+parent,(commit+' '+parent).strip()])
    lines=git(db,'diff-tree','--stdin','--root','-r','--no-abbrev','--no-renames',
              '--raw','--',*paths,stdin='\n'.join(request)+'\n').splitlines()
    actual=set()
    markers=0
    for line in lines:
        if line.startswith('edge '):
            _,commit,parent=line.split(' ')
            markers+=1
        elif line.startswith(':'):
            header,path=line.split('\t')
            _,_,a,b,_=header.split()
            if a!=b:actual.add((commit,parent,path,a,b))
        else:assert line==commit,line
    assert markers==len(request)//2
    assert actual==expected,(len(actual),len(expected),list(actual^expected)[:2])
    print(len(parents),markers,len(paths),len(actual),len({x[0] for x in actual}))
    rows={r['id']:r for r in read('Disputed-Lineage')}
    sibling={}
    for e in events:
        if e['phase']!='descendant' or e['to_state']!='original':continue
        assert e['action']=='copy-or-move' and e['role']=='candidate'
        r=rows[e['id']]
        assert r['mechanism']=='derived-delay'
        key=r['id'],e['path']
        for f in [e['path'],r['project']]:
            tree=et.parse(str(Path('Bin')/f),et.XMLParser(encoding='windows-1251',resolve_entities=False))
            node,=tree.xpath(r['xpath'])
            owner=node.getparent().getparent()
            trainer=owner.getparent().getparent()
            assert owner.get('Class')==r['owner'] and trainer.get('Class')=='NNeuronTrainer'
            ix=int(owner.tag.removeprefix('Source'))-1
            offset=float(trainer.findtext('Parameters/Delay').replace(',','.'))
            pattern=float(trainer.findtext('Parameters/InputPattern').replace(',','.').split()[ix])
            stored=float(node.text.replace(',','.'))
            assert stored==float(r['before_mass' if f==e['path'] else 'after_mass'].replace(',','.'))
            assert pattern==float(r['after_mass'].replace(',','.'))
            assert pattern+offset==float(r['saved_full_profile'])
        value=[*key,e['identical_parent_paths'],e['to_blob'],pattern,offset,pattern+offset]
        assert sibling.setdefault(key,value)==value
    assert len(sibling)==16
    write('Disputed-Sibling','id other_file parent_copy blob pattern offset sum',sibling.values())

if __name__=='__main__':
    verify()

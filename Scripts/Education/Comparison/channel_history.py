"""Follow the combined channels in the pooled PulseLib history and Bin XML."""
from channel_study import path,source,store,git,write,read
from parallel_parents import defaultdict,objects,blobs,zero
from channel_timing import Path,read as xml
from datetime import datetime
import re

def history():
    refs=defaultdict(set)
    for r in read('Reset-Coverage'):
        if r['type']=='commit':refs[r['sha']].add(r['ref'])
    refs[source].add('work/nm-education')
    def witness(key):return min(refs[key],key=lambda ref:(not ref.startswith('refs/heads/'),len(ref),ref))
    data=git(store,'log','--stdin','--topo-order','--format=%H%x09%P%x09%cI%x09%s',
             stdin=''.join(k+'\n' for k in sorted(refs)))
    cutoff=datetime.fromisoformat(git(store,'show','-s','--format=%cI',source).strip())
    graph=[]
    for line in data.splitlines():
        key,parents,when,summary=line.split('\t',3)
        for p in parents.split():refs[p].add(witness(key))
        if datetime.fromisoformat(when)<=cutoff:graph.append((key,parents.split(),when,summary))
    trunk=set(git(store,'rev-list',source).splitlines())
    ids={k for k,ps,_,_ in graph}|{p for _,ps,_,_ in graph for p in ps}
    rows=[];methods=[]
    for file in (path,path[:-3]+'h'):
        mapping=objects(store,[k+':'+file for k in ids])
        index={k:zero if mapping[k+':'+file].endswith(' missing') else mapping[k+':'+file].split()[0] for k in ids}
        values=blobs(store,index.values())
        if file==path:
            for oid,lines in sorted(values.items()):
                if oid==zero:continue
                for cls in ('NPulseSynChannel','NContinuesSynChannel'):
                    text=b'\n'.join(lines).decode('utf8','replace')
                    def method(name):
                        m=re.search(r'bool\s+'+cls+r'::'+name+r'\([^)]*\)\s*\{(.*?)^\}',text,re.S|re.M)
                        if not m:return ''
                        return re.sub(r'\s+','',re.sub(r'//[^\n]*','',m[1]))
                    f=method('AReset')
                    calc=method('ACalculate2') or method('ACalculate')
                    if f:assert calc
                    role='absent' if not f else 'parent' if 'GetItem(n)->GetOwner(' in f else (
                        'direct' if 'GetCItem(n)' in f or 'GetItem(n)' in f else 'no lookup')
                    methods.append([oid,cls,role,'VSecretionTC=' in f,'VDissociationTC=' in f,'PreOutput' in f,
                                    'VSecretionTC=' in method('SetSecretionTC'),'VDissociationTC=' in method('SetDissociationTC'),
                                    'SynapticInputs' in calc,'SumSynapticInput' in calc,'InhibitionCoeff' in calc])
        for k,ps,when,summary in graph:
            oid=index[k]
            if (ps and all(index[p]==oid for p in ps)) or (not ps and oid==zero):continue
            for n,p in enumerate(ps or [None],1):
                rows.append([file,k,when,witness(k),'ancestor' if k in trunk else 'parallel',n,p,
                             index[p] if p else zero,oid,any(index[i]==oid for i in ps),summary])
        print(file,len(ids),len(values)-1)
    write('Channels-History','file commit date witness relation index parent before after inherited subject',rows)
    write('Channels-Methods','blob type source reset_rise reset_decay reset_state live_rise live_decay port sum inhibition',methods)
    print(len(graph),len(rows),len(methods))

def census():
    rows=[]
    for p in sorted(Path('Bin/Configs').rglob('Model_00.xml')):
        if not re.search(rb'Class="(?:NP(?:LT)?|NC)Syn(?:Exc|Inh)?Channel"',p.read_bytes()):continue
        model=xml(p).find('Model')
        def component(addr):
            obj=model
            for tag in addr.split('.'):
                obj=obj.find('Components/'+tag)
                assert obj is not None,addr
            return obj
        for link in model.find('Links'):
            item=link.find('Item')
            for c in link.findall('Connector'):
                if c.get('Name') not in ('SynapticInputs','ChannelInputs'):continue
                typ=component(c.text).get('Class')
                if not re.fullmatch(r'(?:NP(?:LT)?|NC)Syn(?:Exc|Inh)?Channel',typ):continue
                src=component(item.text).get('Class')
                role='potential' if c.get('Name')=='ChannelInputs' else (
                    'conductance' if src=='NPSynapse' and item.get('Name')=='Output' else 'level')
                rows.append([p.as_posix(),component(c.text.rsplit('.',2)[0]).get('Class'),c.text,typ,c.get('Name'),
                             item.text,src,item.get('Name'),role])
    write('Channels-Links','file neuron channel type port source class output mode2_role',rows)
    print(len(rows))
if __name__=='__main__':history();census()

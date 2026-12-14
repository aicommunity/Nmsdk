from copy import deepcopy
from projects import read

extra=[('Slow','GeneratorTrace')]+[('NSlow.Soma'+str(i)+'.'+channel+'Channel','Output')
                                 for i in [1,2] for channel in ['Exc','Inh']]


def attach(d):
    p=d/'Model_00.xml'
    tree=read(p)
    links=tree.find('Model/Links')
    src=next(x for x in links if len(x)==2 and x.findtext('Connector')=='Recorder')
    for name,signal in extra:
        x=deepcopy(src)
        x.find('Item').text=name
        x.find('Item').set('Name',signal)
        orig=next((v for v in links if v.findtext('Item')==name and v.find('Item').get('Name')==signal),None)
        if orig is None:
            links.append(x)
        else:
            orig.append(x.find('Connector'))
    links.set('Size',str(len(links)))
    from lxml import etree
    p.write_bytes(etree.tostring(tree,encoding='windows-1251',xml_declaration=False))

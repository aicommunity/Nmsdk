"""Migrate only the pre-property NM-PN links. Run on a clean pre-migration checkout."""
from worker import *
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as xml
docs=root/'Docs/GUI/NeuronLab'
ports=['Output','OutputPotential','OutputFrequency','OutputPulseTimes']
mapping={'NPSynapse':'Input','NPNeuronMembrane':'InputFeedbackSignal','NPLTZoneNeuronMembrane':'InputFeedbackSignal',
         'NPLTZone':'Inputs','NPNeuronChannel':'ChannelInputs'}
def process(folder):
    file=next(folder.glob('Model*.xml'))
    raw=file.read_bytes()
    doc=xml.fromstring(raw,xml.XMLParser(encoding='windows-1251',remove_blank_text=True))
    model=doc.find('Model')
    classes={}
    def visit(e,prefix):
        for x in e.findall('Components/*'):
            path=prefix+x.tag
            classes[path]=x.get('Class')
            visit(x,path+'.')
    visit(model,'')
    links=model.find('Links')
    translated=0
    existing={}
    for elem in list(links):
        output=elem.find('Item')
        before=output.get('Name')
        if before.startswith('DataOutput'):
            output.set('Name',ports[int(before[10:])])
            translated+=1
        key=(output.text,output.get('Name'))
        for target in elem.findall('Connector'):
            if target.get('Name').startswith('DataInput') or target.get('Name')=='InputChannels':
                target.set('Name',mapping[classes[target.text]])
                translated+=1
        if key in existing:
            for x in elem.findall('Connector'):existing[key].append(x)
            links.remove(elem)
        else:existing[key]=elem
    assert translated
    explicit=0
    for path,kind in classes.items():
        parent=path.rpartition('.')[0]
        if kind!='NPSynapse' or classes.get(parent)!='NPNeuronChannel':continue
        row=xml.SubElement(links,'elem',Type='ULink')
        xml.SubElement(row,'Item',Type='ULinkSide',Name='Output',Index='-1').text=path
        xml.SubElement(row,'Connector',Type='ULinkSide',Name='SynapticInputs',Index='-1').text=parent
        explicit+=1
    links.set('Size',str(len(links)))
    # Replace only the original Links block, keep all component bytes and parameters intact.
    start=raw.index(b'<Links ');end=raw.index(b'</Links>',start)+8
    xml.indent(links,space='\t',level=2)
    file.write_bytes(raw[:start]+xml.tostring(links,encoding='windows-1251',xml_declaration=False)+raw[end:])
    readme=folder/'README.md'
    text=readme.read_text(encoding='utf-8-sig')
    title,rest=text.split('\n',1)
    note=f"""## Рабочий вариант для NeuroModeler

До миграции Rdk пропускал связи с прежними числовыми именами входов и выходов. Обновлено имён портов — {translated}. Добавлено явных связей вложенных синапсов с каналами — {explicit}. Значения параметров сохранены. Схема представляет реконструкцию с современными интерфейсами. Исходная реализация не служит численным эталоном.

Проверьте сборку и первые 200 мс. Сравните Output входных генераторов, выходы каналов и OutputPotential пороговой зоны, затем продлите расчёт за начало задержанного воздействия. Ожидается конечная запись всех доступных сигналов с подключёнными источниками. Отсутствие разряда на коротком интервале само по себе не означает ошибку. Контроль лаборатории получен после миграции.

### Исходное описание постановки
"""
    rest=re.sub(r'^\*\*Статус валидации.*$','',rest,flags=re.M)
    readme.write_text(title+'\n\n'+note+rest,encoding='utf8')
    return dict(name=folder.name,ports=translated,synapses=explicit,links=len(links.findall('elem/Connector')))
if __name__=='__main__':
    base=Path(sys.argv[1])
    folders=sorted(samples.glob('NM-PN-*'))
    assert len(folders)==10
    with ZipFile(docs/'original-nmpn.zip','x',ZIP_DEFLATED) as z:
        for folder in folders:
            for file in folder.rglob('*'):
                if file.is_file():z.write(file,file.relative_to(samples))
            for file in (base/folder.name/'0').glob('*'):
                z.write(file,'before/'+folder.name+'/'+file.name)
    results=[process(f) for f in folders]
    (docs/'nm-pn.json').write_text(json.dumps(results,indent=2))

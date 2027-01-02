"""Build-time review of public sample inputs. No binaries are copied or run here."""
from __future__ import annotations

import argparse
from collections import Counter
from html import unescape
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote
import zlib

from layout import digest, document, load, require, safe_path, safe_file, unique, write_new
from release import STYLES, canonical_hash, reviewed, build_tree, materialize

HERE = Path(__file__).resolve().parent
NEURON = 'Bin/Configs/SpikeSamples/NM-Neurons/'
LAB = 'Bin/Configs/NeuronLab/'
TRAINING = 'Bin/Configs/StructuralTraining/Catalog/'
EXAMPLE = 'Developer/PulseExample/'
NAMES = ('project.ini','Model_00.xml','Parameters_00.xml','Interface.xml','README.md')
PILOT = ('Fig5.dat','Fig5.json','Iris2022.json')
# These occurrences are ordinary GUI vocabulary or CMake / C++ syntax.
# Each individual file is additionally pinned by its complete SHA-256.
VOCAB = {
    'Bin/Help/en/components.html': {'internal'},
    'Bin/Help/en/training-parameters.html': {'internal'},
    'Bin/Help/en/designer.html': {'draft'},
    'Bin/Help/en/tcp-server-widget.html': {'closed'},
    'Bin/Styles/default.qss': {'internal'},
    STYLES+'default.qss': {'internal'},
    'Developer/CMakeLists.txt': {'private'},
    'Bin/ClDesc/PulseLibrary/ru-RU/NPulseChannelCableMulti.xml': {'internal'},
    EXAMPLE+'compat/CourseCompute.cpp': {'private'},
}
CRLF_ARCHIVES = {'NM-PN-01-HebbNeuron-1M1St1In1','NM-PN-01-Neuron-1M1St1In1',
    'NM-PN-02-Neuron-1M1St3In3','NM-PN-03-Neuron-4M4D3St3In',
    'NM-PN-04-Neuron-3M1St3In3','NM-PN-05-Neuron-4M1D3St3In','NM-PN-06-Neuron-1M4D3St3In',
    'NM-PN-07-LtmNeuron-1M1St3In3','NM-PN-08-LtmNeuron-3M1St3In3','NM-PN-NeuronSizeActivity'}


def scan_content(path, data, pattern):
    suffix=Path(path).suffix
    if suffix=='.dat':
        return  # checked against the reference header separately
    if suffix=='.png':
        require(data.startswith(b'\x89PNG\r\n\x1a\n'), 'Invalid PNG: '+path)
        return
    try:
        text=data.decode('utf-8-sig')
    except UnicodeDecodeError:
        text=data.decode('cp1251')
    if suffix=='.json':
        text+='\n'+json.dumps(json.loads(text),ensure_ascii=False)
    text=unquote(unescape(text))
    found={m[0].lower() for m in pattern.finditer(text)}
    require(found<=VOCAB.get(path,set()),'Unreviewed marker in '+path)
    require(not re.search(r'(?i)-----BEGIN (?:\w+ )?PRIVATE KEY-----|\\(?:object|field|pict|objdata)\b',text),
            'Non-text object or secret: '+path)
    if not path.endswith('/gui-start.html'):
        require(not re.search(r'(?i)(?<![a-z0-9])(?:[a-z]:[\\/]|/home/|/Users/|/mnt/|/tmp/)',text),
                'Unexpected local path: '+path)


def verify_frame(data, header, control):
    require(header['version']==1 and type(header['rows']) is int and header['rows']>0 and
            isinstance(header['columns'],list) and header['columns'], 'Invalid archive header')
    expected=header['rows']*len(header['columns'])*8
    require(0<expected<=64*1024**2 and int.from_bytes(data[:4],'big')==expected,'Invalid archive dimensions')
    z=zlib.decompressobj()
    raw=z.decompress(data[4:],expected+1)
    require(z.eof and not z.unused_data and not z.unconsumed_tail and len(raw)==expected,
            'Invalid compressed data')
    if control:
        require(digest(raw)==control,'Unexpected reference trace')


def catalog_inputs(src):
    """Expand only the two trusted catalogs. The expansion must equal the frozen positive list."""
    out=set()
    variants=[]
    origins=Counter()
    safety=[]
    for group,folder,base,count in [('neuron',LAB,NEURON,68),('structural',TRAINING,'Bin/Configs/',272)]:
        path=folder+'catalog.json'
        out.add(path)
        doc=load(safe_file(src,path))
        require(len(doc['projects'])==count,'Check catalog version')
        unique([p['name'] for p in doc['projects']],'Duplicate variant')
        for v in doc['projects']:
            path=base+safe_path(v['path'])
            parent,ini=path.rsplit('/',1)
            require(ini in {'Project.ini','project.ini'},'Invalid project')
            source=safe_file(src,path).read_bytes()
            if re.search(rb'<ProjectAutoSave(?:State)?Flag>1<',source):
                safety.append(v['name'])
            fields={k.decode():s.decode('ascii') for k,s in re.findall(
                rb'<(InterfaceFileName|ModelFileName|ParametersFileName|StatesFileName|ProjectDescriptionFileName)>([^<]+)</\1>',source)}
            required={ini,'README.md',*fields.values()}
            require({'InterfaceFileName','ModelFileName','ParametersFileName'}<=fields.keys(),'Missing project files')
            if group=='neuron':
                require(required<={'Project.ini','project.ini','Model_00.xml','model.xml','Parameters.xml',
                    'Parameters_00.xml','Interface.xml','README.md','Description.rtf','States_00.xml'},
                    'Unexpected neuron file')
                model=safe_file(src,parent+'/'+fields['ModelFileName']).read_bytes()
                lf=model.replace(b'\r\n',b'\n')
                crlf=lf.replace(b'\n',b'\r\n')
                if digest(model)==v['source']:
                    origins['raw']+=1
                elif digest(lf)==v['source']:
                    origins['lf']+=1
                elif digest(crlf)==v['source']:
                    origins['crlf']+=1
                else:
                    # Historical hashes kept CRLF outside Links and LF inside it.
                    mixed=re.sub(rb'<Links .*?</Links>',lambda m:m[0].replace(b'\r\n',b'\n'),crlf,flags=re.S)
                    require(v['name'] in CRLF_ARCHIVES and digest(mixed)==v['source'],'Unknown neuron source')
                    origins['links_only']+=1
                for extra in ('','-sim') if v.get('companion') else ('',):
                    ref=LAB+'References/'+safe_path(v['name']+extra)
                    header=load(safe_file(src,ref+'.json'))
                    verify_frame(safe_file(src,ref+'.dat').read_bytes(),header,None if extra else v['control_sha256'])
                    out.update([ref+'.json',ref+'.dat'])
                category=v['kind']
            else:
                require(required<=set(v['files']),'Missing project dependency')
                required=set(v['files'])
                require(required<=set(NAMES)|{'Project.ini','Description.rtf','input_data.txt','patterns.json',
                        'autoPreset.json','reference.json','norm_matrix.txt','testing_input.txt'},'Unexpected training input')
                for file,expected in v['files'].items():
                    data=safe_file(src,parent+'/'+file).read_bytes()
                    lf=data.replace(b'\r\n',b'\n')
                    require(expected in {digest(data),digest(lf),digest(lf.replace(b'\n',b'\r\n'))},
                            'Different structural project input: '+parent+'/'+file)
                category=v['action']
            out.update(parent+'/'+file for file in required)
            variants.append([group,v['name'],category,path])
    out.update([TRAINING+'epochs.svg',LAB+'Stationary.csv'])
    require(len({v[-1] for v in variants})==338,'Catalog project count')
    return out,variants,dict(origins),safety


def assess(roots, frozen):
    src=roots['source']
    sys.path.insert(0,str(src/'Scripts/ResearchPortal'))
    # Both imports are the build tools from the selected, trusted checkout.
    # No subprocess or repository operation is used by these entry points.
    from inventory import RESTRICTED
    import portal_assets
    for name in ('inventory','portal_assets'):
        require(Path(sys.modules[name].__file__).resolve().parent==(src/'Scripts/ResearchPortal').resolve(),
                'Mixed source trees')
    embedded,pilots,_=portal_assets.sources(src)
    for route,path in [('/components.js','App/ResearchPortal/web/components.js'),
            *[('/components/'+name,'Bin/Help/ru/components/'+name) for name in ('ComponentGuide.json','properties.json')]]:
        require(route in embedded,'Missing public guide')
        embedded[route]=safe_file(roots['assets'],path).read_bytes()
    require(frozen['embedded']=={k:canonical_hash(k,blob) for k,blob in embedded.items()},'Portal resource bytes changed')
    for key in PILOT:
        path=LAB+'References/'+key if key=='Fig5.dat' else 'App/ResearchPortal/data/'+key
        require(pilots[key]==safe_file(roots['assets'],path).read_bytes(),'Pilot data changed')
    catalog,variants,forms,autosave=catalog_inputs(roots['assets'])
    require(catalog=={r[1] for r in frozen['files'] if r[1].startswith('Bin/Configs/')},'Catalog allowlist changed')
    require(variants==frozen['variants'],'Experiment paths changed')
    sizes=Counter()
    counts=Counter()
    for origin,path,size,sha in frozen['files']:
        data=safe_file(roots[origin],path).read_bytes()
        require(len(data)==size and digest(data)==sha,'Unapproved bytes: '+path)
        scan_content(path,data,RESTRICTED)
        sizes[origin]+=size
        counts[origin]+=1
    entries={p.name for p in (roots['addon']/EXAMPLE/'Example01').iterdir()}
    require(set(NAMES)==entries,'Unexpected Developer project')
    for name in ('dark-theme.json','dark.qss','default.qss','theme.json','icons/checkbox-checked.svg',
                 'icons/checkbox-checked-dark.svg'):
        common=safe_file(roots['assets'],'Bin/Styles/'+name).read_bytes()
        local=safe_file(roots['assets'],STYLES+name).read_bytes()
        require(canonical_hash(name,common)==canonical_hash(name,local),'Different GUI style edition')
    files={f:digest(safe_file(roots['addon'],EXAMPLE+'Example01/'+f).read_bytes().replace(b'\r\n',b'\n'))
           for f in NAMES}
    project_id=digest(document(files).rstrip(b'\n'))
    require(project_id.encode() in safe_file(src,EXAMPLE+'compat/CourseProtocol.h').read_bytes(),
            'Developer fixture and service disagree')
    return {'variants':len(variants),'projects':len({v[-1] for v in variants}),
            'neuron_origin_forms':forms,'copy_before_opening':autosave,
            'archivePairs':sum(p.endswith('.dat') for p in catalog),
            'embeddedPortalEntries':len(embedded),'portalData':sorted(pilots),'developerProfile':project_id,
            'files':dict(counts),'bytes':dict(sizes)}


def examples(src):
    result=['# Примеры для проверки состава', '',
            'В таблицах перечислены исходные проекты из двух каталогов. Наличие файлов не доказывает, что расчёт повторён. '
            'Названия и режимы взяты из карточек. Сокращения и номера сохранены. '
            'Указанный путь отсчитывается от корня версии программы.', '']
    for label,folder,prefix in [('Нейронная лаборатория',LAB,NEURON),
                                ('Структурное обучение',TRAINING,'Bin/Configs/')]:
        result.extend(['## '+label,'','| Вариант | Карточка | Режим | Вход |','|---|---|---|---|'])
        for v in load(src/folder/'catalog.json')['projects']:
            title=v['title'].replace('|',r'\|').replace('\n',' ')
            if folder==LAB:
                kind={'archive':'Архив','current':'Контроль текущей модели'}[v['kind']]
                if v.get('companion'):
                    kind+=' и ряд сопоставления'
            else:
                kind=v['actionTitle']
            result.append(f"| `{v['name']}` | {title} | {kind} | `{prefix}{v['path']}` |")
        result.append('')
    result.extend(['## Дополнение Developer','','Учебный проект источника импульсов находится в '
        '`Developer/PulseExample/Example01/project.ini`. Он не включён в число вариантов двух каталогов.',''])
    return '\n'.join(result).encode()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',required=True,type=Path)
    parser.add_argument('--base-build',type=Path,required=True)
    parser.add_argument('--developer-build',type=Path,required=True)
    parser.add_argument('--local-test',action='store_true')
    parser.add_argument('--out',type=Path)
    parser.add_argument('--examples',type=Path)
    parser.add_argument('--export-records',type=Path,help='Separate records and licence for Windows trial builds')
    parser.add_argument('--export-version',help='local independent build reports, for example version03')
    args=parser.parse_args()
    roots=dict(source=args.source.resolve(),builder=HERE,baseBuild=args.base_build.absolute(),
               developerBuild=args.developer_build.absolute())
    from release import paired_exports
    roots['assets']=build_tree(roots['baseBuild'],roots['source'],False,args.local_test)
    roots['addon']=build_tree(roots['developerBuild'],roots['source'],True,args.local_test)
    paired_exports(roots,args.local_test,args.export_version,args.export_records)
    frozen,_,_=reviewed(roots,load(HERE/'Inputs.json'))
    result=assess(roots,frozen)
    if args.out:
        write_new(args.out,document(result))
    if args.examples:
        write_new(args.examples,examples(roots['assets']))
    print(document(result).decode())


if __name__=='__main__':
    main()

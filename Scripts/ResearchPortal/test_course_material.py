"""Independent checks for the public 01–09 course. No GUI, Git, network or model execution."""
import argparse
from copy import deepcopy
from decimal import Decimal
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path
import re
import struct
import sys
import unittest
from xml.etree import ElementTree as ET
import zlib


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WEB = ROOT/'App/ResearchPortal/web'
COURSE = WEB/'course.json'
CASES = HERE/'CourseAnswers.json'
TOPICS = ['Начало работы', 'Основы моделирования', 'Проектирование', 'Нейронные эксперименты',
          'Структурное обучение и классификация', 'Измерения и анализ результатов',
          'Серии вычислительных экспериментов', 'Управление расчётами', 'Самостоятельное исследование']
SKILLS = {'desktop', 'browser', 'model', 'interpretation', 'console', 'network'}
HEADERS = ['t0','t1','CSNM.Output[0]','CSNM.Output[1]','CSNM.Output[2]',
           'IaF.Output[0]','IaF.Output[1]','IaF.Output[2]','PGenerator.Output']
SCHEDULES = {'A': [(801,.5),(800,.25),(802,.5),(800,.75)], 'C': [(801,.5),(800,.25),(802,.5)],
             'D': [(2400,.5)], 'E': [(2401,.5)]}
EVENTS = {'A': [[825],[830]], 'C': [[],[]], 'D': [[817],[820]], 'E': [[817,2417],[820,2420]]}


def unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError('duplicate key')
    return result


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def rows(blob):
    if len(blob) != 3200*9*8:
        raise ValueError('expected 3,200 complete samples')
    data = list(struct.iter_unpack('<9d',blob))
    for k,row in enumerate(data):
        if not (all(math.isfinite(v) for v in row) and abs(row[0]-k/8000)<1e-12
                and abs(row[1]-(k+1)/8000)<1e-12 and
                all((row[i]==0 and row[i+1]==-1) or (row[i]==1 and 0<=row[i+1]<1/8000) for i in [3,6])):
            raise ValueError(f'bad clock or event at tick {k}')
    return data


def events(data):
    return [[k for k,r in enumerate(data) if r[i]] for i in (3,6)]


def pulse_levels(schedule):
    # Later assignments on the same boundary win. Between edges the level is held.
    values = {k:a for k,a in schedule}
    return [values[max(t for t in values if t<=k)] if min(values)<=k else 1 for k in (800,2400)]


def oracle(root):
    from inventory import require
    portal = root/'App/ResearchPortal'
    cfg = root/'Bin/Configs'
    ref = cfg/'NeuronLab/References'
    meta = read(portal/'data/Fig5.json')
    lab = read(ref/'Fig5.json')
    require(all(meta[k]==lab[k] for k in ('columns','hz','kind','rows','sha')), 'unequal references')
    require(meta['columns']==HEADERS and meta['hz']==8000 and meta['rows']==3200, 'clock or layout')
    payload = (ref/'Fig5.dat').read_bytes()
    require(int.from_bytes(payload[:4],'big')==3200*9*8, 'data header')
    z = zlib.decompressobj()
    raw = z.decompress(payload[4:],3200*9*8+1)
    require(z.eof and not z.unused_data and not z.unconsumed_tail, 'data extent')
    data = rows(raw)
    checks = read(root/'Docs/ResearchPortal/Fig5PilotChecks.json')
    require(sha256(raw).hexdigest()==checks['base']['archive']['traceSha256'], 'Fig5 source')
    require(events(data)==[[817,2417],[820,2420]], 'Fig5 discharges')
    require([i for i,r in enumerate(data) if r[8]]==[*range(800,808),*range(2400,2408)], 'input ticks')
    project = cfg/'SpikeSamples/NM-Neurons/Article2022/Fig5'
    config = (project/'project.ini').read_bytes()
    require(b'<GlobalTimeStep>8000</GlobalTimeStep>' in config, 'project clock')
    for file in ('Model_00.xml','Parameters_00.xml'):
        model = ET.fromstring((project/file).read_bytes())
        for name,expected in [('PGenerator',dict(Delay=.1, PulseLength=.001, Frequency=5, Amplitude=1)),
                              ('CSNM',dict(Mode=3,Gain=.3,Ns=1,Nd=0,Nsyn=1)),
                              ('IaF',dict(Mode=2,Gain=1,Ns=1,Nd=0,Nsyn=1))]:
            node = model.find(f'Model/Components/{name}')
            require(node.get('Class')==lab['components'][name], 'model class')
            require(all(float(node.findtext('Parameters/'+key))==v for key,v in expected.items()),name+' setup')
    links = ET.parse(project/'Model_00.xml').findall('Model/Links/elem')
    feed, = [e for e in links if e.findtext('Item')=='PGenerator' and e.find('Item').get('Name')=='Output']
    require({c.text for c in feed.findall('Connector') if c.get('Name')=='Input'}=={'CSNM','IaF'},'common input')
    n=len(data)
    dt=1000/meta['hz']
    before=math.floor(250.2/dt)
    table={}
    def add(key, *fields):
        table[key] = fields
    add('01a',('last','номер такта',n-1),('started','расчётов',0))
    add('01b',('covered','мс',dt),('missing','тактов',n-1))
    add('02a',('step','мс',dt),('start','мс',800*dt),('end','мс',801*dt))
    add('02b',('count','тактов',before),('lower','мс',before*dt),('upper','мс',(before+1)*dt))
    add('03a',('signals','сигналов',len(data[0])-2),('columns','полей',len(data[0])))
    add('03b',('index','индекс',0),('cs','значение',data[817][3]),('ia','значение',data[817][6]))
    edge=next(r[0] for r in data if r[-1]>0)
    latency=[next((r[0]+r[i+1])*1000-edge*1000 for r in data if r[i]==1) for i in (3,6)]
    add('04a',('cs','мс',latency[0]),('ia','мс',latency[1]))
    add('04b',*((name,'разрядов',sum(r[i] for r in data if .1-1e-12<=r[1]<=.1025+1e-12))
               for name,i in [('cs',3),('ia',6)]))
    for key,lo,hi in [('06a',105,200),('06b',305,400)]:
        window = [j for j,r in enumerate(data) if lo-1e-9<=1000*r[1]<=hi+1e-9]
        maxima = [max(window, key=lambda j:data[j][i]) for i in (2,5)]
        cs,ia = [(j+1)*dt for j in maxima]
        extra = []
        if key=='06b':
            require([j*dt for j in maxima]==[314.125,315.5], 'supplied t0 values')
            extra.append(('shift','мс',dt))
        add(key,('cs','мс',cs),('ia','мс',ia),*extra,('delta','мс',ia-cs))
    iris=read(portal/'data/Iris2022.json')
    records=iris['authorRecords']
    truth='0'*50+'1'*50+'0'*50
    require(iris['initial']==51 and iris['additional']==61 and len(records)==14, 'Iris sample')
    for r in records:
        require(re.fullmatch('[01]{150}',r['bits']) and len(r['D'])==len(r['S'])==5,'Iris stage')
    errors=[sum(a!=b for a,b in zip(r['bits'],truth)) for r in records]
    require(errors==iris['publishedErrors'],'Iris totals')
    require(all(r['bits'][50]==str(int(i<9)) and r['bits'][60]==str(int(i>=6))
                for i,r in enumerate(records,1)), 'responses to samples 51 and 61')
    for key,x,y,indices in [('05a',4,5,[54,57,73,78,94,134]),('05b',11,14,[67,96,98,126])]:
        a,b=records[x-1],records[y-1]
        pairs=list(zip(a['bits'],b['bits'],truth))
        changed=[i for i,(u,v,t) in enumerate(pairs,1) if u!=v]
        require(changed==indices and errors[x-1]==errors[y-1], 'Iris differences')
        fixed=sum(u!=t==v for u,v,t in pairs)
        missed=sum(u==t=='1' and v=='0' for u,v,t in pairs)
        if key=='05a':
            add(key,('changed','объектов',len(changed)),('fixed','объектов',fixed),
                ('length','сегментов',b['D'][0]-a['D'][0]))
        else:
            add(key,('changed','объектов',len(changed)),('missed','объектов',missed),
                ('synapses','синапсов',b['S'][0]-a['S'][0]))
    X,Y,P=(15,60,90),(.25,.5,1),(1,2)
    log=[(15,1),(15,2),(60,1),(60,1),(90,1),(90,2)]
    complete=set(log)
    (delay,repeat),=set(product(X,P))-complete
    paired=list(product(zip(X,Y),P))
    add('07a',('filled','точек',len(complete)),('delay','мс',delay),('repeat','номер повтора',repeat))
    add('07b',('grid','расчётов',len(list(product(X,Y,P)))),('pairs','расчётов',len(paired)),
        ('left','расчётов',len(paired[2:])))
    # These are given action records. They do not attest to actions performed by a reader.
    shared=[('submit','browser',1),('resume','desktop',1),('view','browser',1),('view','desktop',1)]
    count=len({r for action,actor,r in shared})
    add('08a',('runs','расчётов',count),('desktop','запусков',shared.count(('submit','desktop',1))),
        ('ticks','тактов',count*n))
    sources=[('submit','queue'),('resume','queue'),('replay','queue'),('start','console')]
    add('08b',('queue','расчётов',sum(a!='resume' and b=='queue' for a,b in sources)),
        ('total','расчётов',sum(a!='resume' for a,b in sources)),('rows','строк',round(meta['hz']*.4)))
    observations=checks['base']['observations']
    for name,schedule in SCHEDULES.items():
        obs=observations[name]
        require([p['height'] for p in obs['pulses']]==pulse_levels(schedule),'pulse '+name)
        require([[v['tick'] for v in obs['discharges'][m]] for m in ['CSNM','IaF']]==EVENTS[name], 'markers '+name)
        for platform in checks['platforms'].values():
            case=platform['cases'][name]
            require([(p['tick'],p['amplitude']) for p in case['submitted']]==schedule,'command order')
            require(case['primary']['trace']==case['replay']['trace'], 'replay')
            require(case['primary']['matchesArchive']==(name=='E'), 'reference comparison')
    def count_events(name,start=0):
        return sum(k>=start for seq in EVENTS[name] for k in seq)
    add('09a',('levelD','безразмерно',pulse_levels(SCHEDULES['D'])[1]),
        ('levelE','безразмерно',pulse_levels(SCHEDULES['E'])[1]),
        ('eventsD','разрядов',count_events('D',2400)),('eventsE','разрядов',count_events('E',2400)))
    add('09b',('firstA','безразмерно',pulse_levels(SCHEDULES['A'])[0]),
        ('firstC','безразмерно',pulse_levels(SCHEDULES['C'])[0]),
        ('secondA','безразмерно',pulse_levels(SCHEDULES['A'])[1]),
        ('eventsA','разрядов',count_events('A')),('eventsC','разрядов',count_events('C')))
    return table


def check_public(course, table):
    from inventory import check_content,require
    require(set(course)=={'language','schema','topics'} and course['schema']==1 and course['language']=='ru','header')
    text=json.dumps(course,ensure_ascii=False)
    check_content(text)
    require(not re.search(r'(?i)https?://|[a-z]:[\\/]|@|\b(?:\d+\.){3}\d+\b|<[/a-z]|[\uFFFD]|(?:Docs|Scripts|App|Bin|Rdk)/',text),
            'public text contains an address, internal path or markup')
    topics=course['topics']
    require([t['title'] for t in topics]==TOPICS,'topic order')
    count=0
    for i,t in enumerate(topics,1):
        key=f'{i:02d}'
        require(set(t)=={'id','title','goal','start','concept','steps','evidence','links','tasks','reflection'}
                and t['id']==key and len(t['steps'])>=3 and len(t['links'])>=2,'structure '+key)
        require(all(len(s)>30 for s in [t['goal'],t['start'],t['concept'],*t['steps']]),'short instructions '+key)
        require(not re.search('сначала (?:изучите|пройдите|завершите) (?:тему|раздел)',t['start'],re.I),'prerequisite')
        require(t['reflection']['question'].endswith('?') and len(t['reflection']['criteria'])>=2,'reflection '+key)
        require(len(t['evidence'])>=2 and all(set(e)=={'skill','title','check'} and e['skill'] in SKILLS
                and e['title'] and e['check'] for e in t['evidence']),'skills '+key)
        require([a['kind'] for a in t['tasks']]==['practice','transfer'],'exercise pair '+key)
        for a,b in zip(t['tasks'],reversed(t['tasks'])):
            task=key+('a' if a['kind']=='practice' else 'b')
            require(a['id']==task and set(a)=={'id','title','kind','prompt','fields','hint','solution','pitfall'},
                    'task '+task)
            require(all(a[k] and a[k]!=b[k] for k in ('title','prompt','hint','solution','pitfall')),'repeated '+task)
            require(len(a['fields'])==len(table[task]) and a['fields']!=b['fields'],'answer structure '+task)
            for f,(field,unit,expected) in zip(a['fields'],table[task]):
                tolerance=.0005 if task=='04a' else 0
                require(set(f)=={'id','label','unit','answer','tolerance'} and f['label'] and f['id']==field
                        and f['unit']==unit, 'unit or field '+task+' '+field)
                require(all(type(f[k]) in (int,float) and math.isfinite(f[k]) for k in ['answer','tolerance'])
                        and f['answer']==expected and f['tolerance']==tolerance, 'numeric key '+task+' '+field)
                count+=1
    require(count==53,'answer count')
    require({e['skill'] for t in topics for e in t['evidence']}==SKILLS,'skill coverage')


def check_links(course, root):
    from inventory import require
    portal=root/'App/ResearchPortal/web'
    guide=read(portal/'guide.json')['pages']
    ui=(portal/'index.html').read_text(encoding='utf-8-sig')
    routes=(portal/'portal.js').read_text(encoding='utf-8-sig')
    for topic in course['topics']:
        for link in topic['links']:
            require(link['label'] and set(link) in ({'label','section'},{'label','guide'}),'link structure')
            if 'section' in link:
                slug=link['section']
                require(slug in {'fig5','fig5-signals','iris2022','control','servers'} and
                        f'id="{slug}"' in ui and f"'{slug}'" in routes,'section '+slug)
                continue
            match=re.fullmatch(r'([a-z0-9-]+)\.html#([a-z0-9-]+)',link['guide'])
            require(match is not None, 'link format')
            page,anchor=match.groups()
            require(page in guide and any(e['id']==anchor for e in guide[page]['entries']), 'web '+link['guide'])
            path=Path('Bin/Help/ru')/(page+'.html')
            require((root/path).read_text(encoding='utf-8-sig').count(f'<a name="{anchor}"')==1,
                    'guide '+link['guide'])


def starter(root):
    checks=read(root/'Docs/ResearchPortal/Fig5PilotChecks.json')
    source=checks['base']['observations']
    cases=next(iter(checks['platforms'].values()))['cases']
    records=[]
    for name in ('D','E','A','C'):
        observation=source[name]
        # Allowlist the numeric fields. No IDs, host metadata or file names.
        commands=[{'tick':c['tick'],'amplitude':c['amplitude']} for c in cases[name]['submitted']]
        intervals=[{'first':p['tick'],'last':round(8*p['end_ms'])-1,'level':p['height']}
                   for p in observation['pulses']]
        markers={m:[e['tick'] for e in observation['discharges'][m]] for m in ['CSNM','IaF']}
        records.append(dict(variant=name,commands=commands,intervals=intervals,markers=markers))
    return {'schema':1,'language':'ru','topic':'09','title':'Fig5. Измерения четырёх вариантов',
            'source':'Архив контрольных расчётов NeuroModeler для Fig5 с изменением амплитуды. '
                     'Это дополнительные эксперименты к исходной модели. Они не входят в данные рисунка статьи.',
            'scope':'Выдержка охватывает все 3 200 тактов входа и маркеров двух моделей. '
                    'Потенциалы и внутритактовые смещения в эту таблицу не включены. '
                    'Чтение таблицы не подтверждает собственный запуск или повтор.',
            'conditions':{'hz':8000,'ticks':3200,'initialAmplitude':1},
            'reading':'Номер первого такта равен 0. Команды перечислены в порядке ввода. '
                      'У каждого ненулевого участка сигнала PGenerator.Output указаны первый и последний такты включительно '
                      'и безразмерная высота. За пределами этих участков сигнал равен нулю. '
                      'Для CSNM и IaF перечислены такты с единичным маркером Output[1]. '
                      'Пустой список означает, что во всей полной записи единичных маркеров не обнаружено.',
            'records':records}



def check_pilot(pilot):
    from inventory import require
    folder=pilot/'pairs'
    report=read(folder/'fig5-pairs.json')
    require(report['status']=='passed','pilot')
    for name,schedule in SCHEDULES.items():
        pair=report['cases'][name]
        original=pair['primary']
        replay=pair['replay']
        require(replay['id']!=original['id'] and replay['replayOf']==original['id'] and
                replay['originalReceiptSha256']==original['receiptSha256'] and replay['comparison']=='match','binding')
        for run,actor in [(original,'browser'),(replay,'replay')]:
            require(re.fullmatch(r'[1-9]\d*',run['id']), 'run ID')
            payload=(folder/'runs'/run['id']/'output/trace.bin').read_bytes()
            require(sha256(payload).hexdigest()==run['traceSha256']==original['traceSha256'],'sample hash')
            sequence=[(int(c['completedTicks']),c['accepted']) for c in run['changes']]
            require(sequence==sorted(schedule,key=lambda c:c[0]) and all(c['actor']==actor and
                c['runId']==run['id'] for c in run['changes']),'actual applied commands')
            data=rows(payload)
            require(events(data)==EVENTS[name], 'markers in raw data')
            a,b=pulse_levels(schedule)
            require([v[8] for v in data]==[0]*800+[a]*8+[0]*1592+[b]*8+[0]*792,'pulses in raw data')


class CourseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0,str(ROOT/'Scripts/ResearchPortal'))
        cls.course=read(COURSE)
        cls.expected=oracle(ROOT)

    def test_answers_and_materials(self):
        check_public(self.course,self.expected)

    def test_starter(self):
        from inventory import check_content
        extract=read(WEB/'course-starter.json')
        check_content(json.dumps(extract,ensure_ascii=False))
        self.assertEqual(extract,starter(ROOT))
        for r in extract['records']:
            name=r['variant']
            self.assertEqual([(p['tick'],p['amplitude']) for p in r['commands']],SCHEDULES[name])
            self.assertEqual([r['markers'][m] for m in ('CSNM','IaF')],EVENTS[name])
            self.assertEqual([(a['first'],a['last'],a['level']) for a in r['intervals']],
                             [(i,i+7,v) for i,v in zip([800,2400],pulse_levels(SCHEDULES[name]))])

    def test_reference_links(self):
        check_links(self.course,ROOT)

    def test_distinct_anchors(self):
        for topic in self.course['topics']:
            destinations=[l.get('section',l.get('guide')) for l in topic['links']]
            self.assertEqual(len(destinations),len(set(destinations)))

    def test_start_links(self):
        topics = self.course['topics']
        self.assertEqual(sum(len(t['links']) for t in topics), 43)
        self.assertEqual(sum(len(t['evidence']) for t in topics), 21)
        links = {t['id']: {link.get('guide') for link in t['links']} for t in topics}
        self.assertIn('configuration-wizard.html#step', links['03'])
        self.assertIn('gui-start.html#scenario', links['01'])
        self.assertIn('service-start.html#portal', links['01'])

    def test_mutations(self):
        for topic in self.course['topics']:
            for task in topic['tasks']:
                for f in task['fields']:
                    for key,value in [('unit','?'),('answer',f['answer']+1),('tolerance',1)]:
                        orig=f[key]
                        try:
                            f[key]=value
                            with self.assertRaises(ValueError):
                                check_public(self.course,self.expected)
                        finally:
                            f[key]=orig
        for key,value in [('section','other'),('guide','designer.html#missing')]:
            bad=deepcopy(self.course)
            bad['topics'][0]['links'][0]={'label':'Проверка',key:value}
            with self.assertRaises(ValueError):
                check_links(bad,ROOT)
        for key,value in [('start',''),('concept','Неверная подпись с адресом https://example.invalid')]:
            bad=deepcopy(self.course)
            bad['topics'][0][key]=value
            with self.assertRaises(ValueError):
                check_public(bad,self.expected)

    def test_response_boundaries(self):
        # Editor's fixtures for later browser integration. No runtime progress is being checked.
        cases=read(CASES)
        self.assertEqual(sorted(c['task'] for c in cases),sorted(self.expected))
        for case in cases:
            key=case['task']
            expected={field:(unit,Decimal(str(value))) for field,unit,value in self.expected[key]}
            eps=Decimal('0.0005') if key=='04a' else Decimal(0)
            self.assertEqual(set(case['accepted']),set(expected))
            for field,text in case['accepted'].items():
                reference=expected[field][1]
                shown=Decimal(text.replace(',','.'))
                self.assertEqual(shown,reference.quantize(Decimal('0.001')) if key=='04a' else reference)
                self.assertLessEqual(abs(shown-reference),eps)
            unit,value=expected[case['field']]
            self.assertEqual(unit,case['unit'])
            self.assertTrue(case['why'])
            def distance(text):
                return abs(Decimal(text.replace(',','.'))-value)
            self.assertGreater(distance(case['wrong']),eps)
            self.assertEqual(distance(case['boundary']['accepted']),eps)
            self.assertGreater(distance(case['boundary']['rejected']),eps)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pilot',type=Path,action='append',default=[])
    args=parser.parse_args()
    for folder in args.pilot:
        check_pilot(folder)
        print('Verified both raw traces of every variant in',folder)
    unittest.main(argv=[sys.argv[0]],verbosity=2)

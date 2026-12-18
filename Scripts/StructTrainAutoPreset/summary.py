from pathlib import Path
import json,re,statistics
root=Path('Reports/StructTrainAutoPreset')
runs=[json.loads(f.read_text()) for f in sorted((root/'_work/runs').glob('*/result.json'))]
ref=json.loads(Path('Bin/Configs/StructTrainAutoPreset/reference.json').read_text(encoding='utf8'))
manifest=json.loads(Path('Bin/Configs/StructTrainClassic/Prepared/manifest.json').read_text(encoding='utf-8-sig'))
for r in runs:
 case=r['name'].rsplit('-r',1)[0].replace('learner-mean','learner-mean51-61')
 if r['name'].startswith('check-'):r['state']='diagnostic'
 if re.match(r'(mode-\d|pattern-change-)',r['name']) and r.get('consistent'):r['state']='snapshot'
 if r['name'].startswith('epoch-') or r['name'].startswith('iris-'):
  expected=14 if case.startswith('epoch-') else 1
  r['state']='observed' if len(r.get('answers',[]))>=expected and all(x['n']==150 for x in r['answers'][:expected]) else 'partial'
  for a in r.get('answers',[]):
   lines=(root/'_work/runs'/r['name']/a['file']).read_bytes().splitlines()
   a['structure']=list(map(int,lines[1].split()))
   a['answers']=[int(z) for z in lines[3:] if z in (b'1',b'0')]
 if r['name'].startswith('reload-'):
  idx=int(case.split('-')[1])
  r['from']=manifest['warm_sequence'][idx-1]['id']
  r['to']=manifest['warm_sequence'][idx]['id']
 def same(x):return all(r.get(k)==x[k] for k in ('dendrites','synapses'))
 previous=[x for x in ref['V1C'] if x['case']==case and x['status']=='completed']
 arch=[x for x in ref['archive']['cold'] if x['kind']+'-'+str(x['id'])==case]
 if r['name'].startswith('reload-'):
  arch=[ref['archive']['warm'][(int(r['name'][-1])-1)*90+idx-1]]
 for tag,group in [('archive',arch),('V1C',previous)]:
  r[tag]=None if not group or r['state']!='complete' else any(map(same,group))
(root/'measurements.json').write_text(json.dumps(runs,ensure_ascii=False,indent=2),encoding='utf8')
for tag in ['archive','V1C']:
 v=[r[tag] for r in runs if r[tag] is not None and 'speed' not in r['name']]
 print(tag,sum(v),len(v))
for x in runs[:8]:print(x['name'],x['state'],x.get('dendrites'),x.get('synapses'),round(x['wall'],2),len(x.get('answers',[])))

traces=[]
for path in sorted((root/'_work/traces').glob('*/trace.json')):
 key=path.parent.name
 if '_' in key:continue
 graph=next((x for x in runs if x['name']=='learner-'+key+'-r1'),None)
 s=(path.parent/'Parameters_00.xml').read_text()
 def read(k):return re.search('<'+k+' [^>]*>(.*?)</'+k+'>',s)[1]
 text=next((path.parent/'EventsLog').glob('*INFO*')).read_text(errors='replace')
 its=re.findall(r'Training: iteration=(\d+) ',text)
 rec=dict(key=key,iterations=len(its),need=read('IsNeedToTrain'))
 for k,field in [('DendriteLength','dendrites'),('NumSynapse','synapses')]:
  rec[field]=list(map(int,read(k).split()))
 rec['same']=graph is not None and all(graph.get(k)==rec[k] for k in ('dendrites','synapses'))
 for k in ['Dissynchronization','AmpDifference','MaxIterSomaAmp']:
  values=re.findall(r'num=(\d+) dt=[^\n]*? '+k+r'=([^\s]+)',text)
  assert [int(i) for i,x in values[-5:]]==list(range(5))
  rec[k]=[float(x) for i,x in values[-5:]]
 traces.append(rec)
 print(key,len(its),rec['need'],rec['same'],max(map(abs,rec['Dissynchronization'])),max(map(abs,rec['AmpDifference'])))
(root/'traces.json').write_text(json.dumps(traces,indent=2))


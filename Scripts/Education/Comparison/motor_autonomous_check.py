"""Validate input provenance and independence after both N05 iteration series."""
from native_edges import Path,read,np,table,sys,digest,checksum
from recurrent_frame import root
import csv,json
from collections import defaultdict

short,long,prior=map(lambda x:Path(x).resolve(strict=True),sys.argv[1:4])
prefix='Results/2015/Motor-Autonomous'
report=[]
for name,base in [('',short),('-Full',long)]:
    by_hz=defaultdict(list)
    with (root/(prefix+name+'.csv')).open(encoding='utf-8-sig') as fp:
        for record in csv.DictReader(fp):by_hz[int(record['Hz'])].append(record)
    assert sorted(by_hz)==[8000,16000,32000]
    for hz,series in by_hz.items():
        assert [x['step'] for x in series]==['direct',*map(str,range(1,len(series)-1)),'repeat']
        assert series[-2]['changes']==series[-1]['changes']=='0'
        assert series[-1]['arrays']==series[-2]['arrays']
        for i,row in enumerate(series):
            d=base/str(hz)/row['step']
            for file,key in [('trace.tsv','trace'),('Model_00.xml','model'),('Parameters_00.xml','parameters')]:
                assert digest(d/file)==row[key]
            m=read(d/'Model_00.xml').find('Model')
            classes={n.tag:n.get('Class') for n in m.find('Components')}
            expected=dict(PGenerator='NPulseGeneratorGrid',NMotor='NSPNeuronBio',NRenshaw='NSPNeuronBio',
                          Motor='NArticleNeuron',Renshaw='NArticleNeuron',Recorder='UStatisticDoubleMatrix')
            if i:expected.update(ReturnLevel='NFileGenerator',ReturnTimes='NFileGenerator')
            assert classes==expected
            connections=set()
            for link in m.find('Links'):
                src=link[0].text
                for dst in link[1:]:
                    a=src.split('.')[0];b=dst.text.split('.')[0]
                    if b in ('NMotor','NRenshaw'):
                        assert a in ('PGenerator','NMotor','NRenshaw','ReturnLevel','ReturnTimes')
                    connections.add((src,link[0].get('Name'),dst.text,dst.get('Name')))
            for signal,side,port in [('Output','Level','Input'),('SwitchOffset','Times','InputSwitchOffset')]:
                assert ('NMotor.LTZone',signal,'NRenshaw.Soma1.ExcSynapse1',port) in connections
                source=('Return'+side,'Output') if i else ('NRenshaw.LTZone',signal)
                assert (*source,'NMotor.Dendrite1_3.InhSynapse1',port) in connections
            if i:
                assert row['input_return']==series[i-1]['output_return']
                assert (row['changes']=='0')==(row['input_return']==row['output_return'])
        first=[int(r['first_index']) for r in series if r['first_index']]
        assert all(q>p for p,q in zip(first,first[1:]))
        with np.load(base/str(hz)/'repeat/states.npz') as data:
            states=dict(data)
        assert len(states)==31 and checksum(states)==series[-1]['arrays']
        ticks=len(states['tick'])
        with np.load(prior/str(hz)/'1/states.npz') as earlier:
            assert set(states)==set(earlier)
            assert all(np.array_equal(v,earlier[k][:ticks]) for k,v in states.items())
        if name:
            with np.load(short/str(hz)/'repeat/states.npz') as earlier:
                assert all(np.array_equal(v[:len(earlier[k])],earlier[k]) for k,v in states.items())
        report.append([hz,ticks,ticks/hz,len(series),len(series)-2,len(states),first[0],first[-1],series[-1]['arrays']])
table(prefix+'-Check','Hz ticks duration_s launches iterations identical_series first_diff_initial first_diff_penultimate arrays',report)

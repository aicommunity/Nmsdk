"""Re-evaluate stored registration, XML and response evidence."""
from pack_activity import check
from pack_projects import profiles,registration,folder,rows,added,special,ports,np,json
from collections import Counter


def test_registration():
    data=rows('Pack-Registration')
    assert len(data)==5168
    groups=Counter((r['profile'],r['mode'],r['phase']) for r in data)
    assert set(groups.values())=={19}
    checks=registration()
    assert [list(map(str,r)) for r in checks]==[list(r.values()) for r in rows('Pack-Checks')]
    for family,expected in [('Fast',[32,32,32,128]),('Asym',[412,432,172,432])]:
        for version,count in zip(['parent','parallel','current','selected'],expected):
            records=[r for r in checks if r[0]==family and r[2]==version]
            assert sum(r[-1] for r in records)==count
            if family=='Asym' and version=='parent':
                assert {r[1] for r in records if not r[-1]}=={added}
    runs=rows('Pack-Runs')
    assert len(runs)==2 and len({r['events_sha256'] for r in runs})==1


def test_projects():
    data=profiles()
    assert data==json.loads((folder/'Settings.json').read_text())
    assert data[special]==data['NSPNeuronGenD005C5e10']
    assert [p for p in data[special] if data[special][p]!=data['Sensitivity250pF'][p]]==[
        'Soma1.ExcChannel.Capacity','Soma1.InhChannel.Capacity']
    report=rows('Pack-XML')
    assert len(report)==360 and sum(int(r['checked']) for r in report)==7200
    assert {(r['input'],r['cycle'],r['file'],r['profile']) for r in report}=={
        (kind,str(cycle),file,name) for kind in ['paired','negative','quiet'] for cycle in [1,2,3]
        for file in ['Model_00.xml','Parameters_00.xml'] for name in data}
    for key,(_,records) in check().items():
        assert [['' if v is None else str(v) for v in r] for r in records]==[list(r.values()) for r in rows(key)]
    counts=rows('Pack-Counters')
    assert len(counts)==360 and len(rows('Pack-Response'))==60
    assert any(int(r['mismatched_samples'])>0 for r in counts if r['version']=='before')
    assert all(int(r['mismatched_samples'])==0 for r in counts if r['version']=='updated')


if __name__=='__main__':
    test_registration()
    test_projects()
    print('Registration, project reload, inhibitory drive and activity checks passed')

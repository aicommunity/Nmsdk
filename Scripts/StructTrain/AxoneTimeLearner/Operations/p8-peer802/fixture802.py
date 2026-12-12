"""Check 799 source fixtures against the sealed 797 reading. Never run Native."""
import ast, hashlib, json, re, struct, sys, traceback
from pathlib import Path
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer802-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_fixture802' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=1073741824,maximum_processes=16,maximum_wall_seconds=600) and
     not P['Native_allowed'] and not P['compiler_allowed'],'fixture_only')
ctx=support.PeerControl(802,Path(__file__),P,source_files=4)
SRC=support.C.parent/'nmsdk-axone-sdks/p8-local800-01'
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/operations-v1/local-recovery-799.json'
CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneLifecycle.cpp'


def checked(path,digest):
    raw=Path(path).read_bytes()
    need(hashlib.sha256(raw).hexdigest()==digest,'sha256_'+str(path))
    return json.loads(raw)


def compare(proof):
    data=checked(proof['reading']['path'],P['reading_sha256'])
    cfg=checked(SRC/'Bin'/CONFIG,P['config_sha256'])
    test=(SRC/CPP).read_bytes()
    need(hashlib.sha1(b'blob '+str(len(test)).encode()+b'\0'+test).hexdigest()==cfg['test_source_blob'],'source_blob')
    ids=['AxoneLifecycle.'+t for t in re.findall(r'TEST_F\(AxoneLifecycle,\s*(\w+)\)',test.decode())]
    need(len(ids)==len(set(ids))==24 and len(cfg['tests'])==3 and set(cfg['tests'])<=set(ids),'test_inventory')
    body=test.decode().split('const RecoveryWindow recoveryWindows[]=')[1].split(';')[0]
    rows=ast.literal_eval(body.replace('{','[').replace('}',']'))
    need([r[0] for r in rows]==[25,50,100,200,480],'five_spans')
    cases=[]
    for i,(span,isi,source,stock,local) in enumerate(rows):
        r,=[v for v in data['conditions'] if v['span_ms']==span and v['window']==0]
        need(r['all_four_terminals_exact'] and r['delays']==[[40,40]]*4,'initial_tree')
        p,=[Path(n) for n in data['verified_sources'] if n.endswith('study.json') and r['attempt'] in n]
        study=checked(p,data['verified_sources'][str(p)]['sha256'])
        a,=[t for t in study['artifacts'] if t['path']=='case.json']
        need(a['encoding']=='identity' and a['raw_sha256']==a['stored_sha256'],'case_identity')
        binding=checked(p.with_name('case.json'),a['raw_sha256'])['training_binding']
        need((binding['span_ms'],binding['M'],binding['frequency_hz'],binding['end_tick'])==
             (span,4,20000,30000) and binding['training_input_policy']['one_ordinary_generator_full_packet_to_every_path']
             and not binding['training_input_policy']['pulse_ordinal_routing'],'physical_inputs')
        target,=binding['receiver_targets']
        original=target['original_row']
        need(original['id']=='matrix_7' and len(isi)==4 and
             isi==cfg['isi_seconds_by_span_ms'][str(span)]==original['isi_s'] and
             [struct.pack('>d',v).hex() for v in isi]==target['isi_binary64_be'],'exact_isi')
        need(source[::2]==original['expected_source_ticks'] and source==sum(r['source'],[]) and len(source)==8,'generator')
        for mode,wanted,counts in [('baseline',stock,'stock'),('local',local,'local')]:
            streams=r[mode]['terminal_intervals']
            need(len(streams)==4 and all(sum(s,[])==wanted for s in streams) and
                 len(wanted)==2*cfg['expected_terminal_counts_per_path'][counts][i],'all_edges_'+mode)
        cases.append(dict(span_ms=span,attempt=r['attempt'],case_sha256=a['raw_sha256'],row=original['id'],
                          isi_binary64_be=target['isi_binary64_be'],stock_count=len(stock)//2,local_prediction=len(local)//2))
    return dict(cases=cases,test_ids=ids,expected_terminal_streams_checked=40,source_windows_checked=5)


def worker():
    v=dict(complete=False,Native_executed=False,compiler_executed=False,scientific_admission=False)
    try:
        own,_=ctx.declaration()
        origin=support.C/'p8-peer797-aqua3060-01'
        prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-treecheck797-closed/'
        for name in ('verification.json','owner.json'):
            need((origin/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],prefix+name),'receipt797')
        proof=support.read(origin/'verification.json')
        need(support.natural(support.read(origin/'owner.json')) and proof['complete'] and
             proof['reading']['sha256']==P['reading_sha256'] and proof['closed_loop_baseline_verified'],'qualified797')
        v.update(compare(proof))
        ctx.declaration()
        v.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'])
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

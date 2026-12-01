"""Read the accepted Train archive; never infer initial Ns from a case name."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import socket
import struct
import sys
from pathlib import Path


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); sys.dont_write_bytecode = True
    assert socket.gethostname().upper() == 'AQUA3060'
    data = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
    source = Path(r'C:\Projects\nmsdk-axone-sdks\6d672d96')
    adapter_path = Path(r'C:\Projects\nmsdk-axone-control\Seal-Server15Attempt-foundation-v2.py')
    assert hashlib.sha256(adapter_path.read_bytes()).hexdigest() == '8f19dfb23e69689a91b45b2a1f2ce561acab2dfba7a764dace3a6e35671975df'
    adapter = load(adapter_path, 'canonical_control_archive')
    pointer = data/'Seals/canonical-pilot-full-379222ec-01/pointer.archive.json'
    adapter.verify(argparse.Namespace(data_root=data, archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
        verify_pointer=pointer, maximum_bytes=8*1024**3, maximum_files=20000))
    native = json.loads(pointer.read_bytes())
    assert native['manifest']['sha256'] == 'e12032f69ae1e2f8a599e0691344b63d16ca91bb4ad9fcaee5f4d9850234ee02'
    assert native['status']['native_checks_passed'] is True
    helper_name = 'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py'
    declaration = json.loads((source/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P2-P8-foundation-integration-v2.json').read_bytes())
    record = next(r for r in declaration['source_records'] if r['workspace_path'] == helper_name)
    assert hashlib.sha256((source/helper_name).read_bytes().replace(b'\r\n', b'\n')).hexdigest() == record['canonical_lf_sha256']
    helper = load(source/helper_name, 'canonical_control_payload')
    sys.path.insert(0, str(source))
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
    folder = data/native['attempt_relative']/'native-gate/native/AxoneCanonicalStudy/span25_c25pf_ns_b128'
    study = json.loads((folder/'study.json').read_bytes())
    records = {r['path']: r for r in study['artifacts']}

    def raw(name):
        return helper.payload(folder, records[name if name in records else name+'.zlib'])

    config = json.loads(raw('condition.json')); archive = json.loads(raw('learned-archive.json'))
    training = json.loads(raw('training.json')); identity = archive['graph']['identity']
    assert identity['valid'] is True and canonical_model_sha256(identity['model']) == identity['sha256']
    nodes = {n['path']: n for n in identity['model']['nodes']}

    def value(path, key):
        v = nodes[path]['parameters'][key]['data']
        return struct.unpack('>d', bytes.fromhex(v['value']))[0] if v['type'] == 'binary64' else int(v['value'])

    banks = []
    for i in range(1, 5):
        bank = '$.Neuron.Dendrite'+str(i)+'_1'
        delay = value('$.Axon.Leaf'+str(i)+'.Delay1', 'DelayTime')
        banks.append({'path': bank, 'synapses': value(bank, 'NumExcitatorySynapses'),
            'resistance_ohm': value(bank+'.ExcSynapse1', 'Resistance'),
            'capacity_f': value(bank+'.ExcChannel', 'Capacity'),
            'internode_delay_s': delay, 'internode_delay_ticks': int(delay*20000)})
    assert config['initial_synapses_per_bank'] == 1 and config['maximum_synapses'] == 128
    assert config['maximum_training_presentations'] == 128 and training['state'] == 'Exact'
    assert all(b['synapses'] == 1 and b['resistance_ohm'] == 86e6 and b['capacity_f'] == 25e-12 for b in banks)
    assert [b['internode_delay_ticks'] for b in banks] == [540, 455, 293, 40]
    result = {'kind': 'axone_canonical_control_parameter_readback', 'schema_version': 1, 'complete': True,
        'model_executed': False, 'native_manifest_sha256': native['manifest']['sha256'],
        'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'learned_archive_raw_sha256': hashlib.sha256(raw('learned-archive.json')).hexdigest(),
        'graph_identity_sha256': identity['sha256'], 'training_state': training['state'],
        'actual_training_presentations': training['actual_presentations'], 'model_epoch': training['model_epoch'],
        'initial_synapses_per_bank': 1, 'maximum_synapses': 128, 'maximum_training_presentations': 128,
        'banks': banks, 'conclusion': 'Both initial and final receiving banks have Ns=1; 128 is a limit, not an initial count. Preserve the fresh Exact requirement for the frozen positive control.'}
    output = args.output.resolve()
    assert output.is_relative_to(Path(r'C:\Projects\nmsdk-axone-control')) and not output.exists()
    with output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2); stream.write('\n')
    print(json.dumps({'complete': True, 'initial_synapses': 1, 'final_synapses': [b['synapses'] for b in banks],
        'delay_ticks': [b['internode_delay_ticks'] for b in banks], 'output_sha256': hashlib.sha256(output.read_bytes()).hexdigest()}))


if __name__ == '__main__':
    main()

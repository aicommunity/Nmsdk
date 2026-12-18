"""A new version on the known C8 or C9 target. Never draw or change any stimulus."""
from pathlib import Path
import time
from . import common_temporal_comparison as cm
from .common_temporal_allocation import verify_seal
from .packet_project_reader import read
from .packet_project_worker import sha, write


def verify_declaration(reader):
    decl = read(reader / 'declaration.json')
    original = read(reader / 'sealed/allocation.json')['declaration']
    if decl.get('name') == 'C8S':
        parent = decl['dendrite']
        cm.require(parent['name'] == 'C8R' and cm.digest(parent) == FROZEN_D['declaration.json']
                   and decl['frozen'] == FROZEN_D and decl['binary'] != parent['binary']
                   and decl['time'] > parent['time'] and decl['commits'] != parent['commits'],
                   'wrong frozen comparator')
    elif decl.get('name') not in ('C8R', 'C9R'):
        cm.require(original == decl, 'protocol differs from commitment')
        return
    commitment = read(reader / 'sealed/commitment.json')
    if decl['name'] == 'C9R':
        cm.require(original['name'] == 'C9' and original['reserve_controls'] and
                   decl['reserve_controls'] and commitment['design'] ==
                   '397c424f2534e1255150bfdfbd21bb4ded3b49a7f342f59f75fb35053fe1f0d2',
                   'wrong C9 predecessor')
    cm.require(original['name'] == ('C9' if decl['name'] == 'C9R' else 'C8') and cm.digest(original) == commitment['declaration']
               and decl['prior_commitment'] == commitment and decl['robust'] is True
               and decl['time'] > original['time'] and decl['binary'] != original['binary']
               and decl['known_target'] is True and decl['commits'] != original['commits'],
               'missing original commitment or new version')
    for key in ('gate', 'test', 'start', 'control', 'protocol', 'budget_seconds',
                'train_host', 'test_hosts', 'cold_host', 'distant_from', 'history'):
        cm.require(decl[key] == original[key], 'changed '+key)


def prepare(reader, previous, binary, commits):
    sealed = previous / 'sealed'
    commitment = read(sealed / 'commitment.json')
    verify_seal(sealed, commitment)
    verify_declaration(previous)
    for m in 'DA':
        for suffix in ('admission', 'result'):
            cm.require(not (previous / (m+'-'+suffix+'.json')).exists(), 'prior release')
    parent = read(previous / 'declaration.json')
    cm.require(parent['name'] in ('C8','C9') and cm.valid_id(binary), 'wrong predecessor')
    reader.mkdir(mode=0o700)
    # Only the reader can follow this link. Archive writers must explicitly
    # omit it until both models have finished the independent panel.
    (reader / 'sealed').symlink_to(sealed.resolve(), target_is_directory=True)
    declaration = dict(parent, name=parent['name']+'R', prior_commitment=commitment, known_target=True,
                       time=time.time(), binary=binary, commits=commits,
                       allocation=f"reuse original {parent['name']}. No redraw or parameter changes.",
                       reader_versions={p.name: sha(p) for p in Path(__file__).parent.glob('*.py')})
    write(reader / 'declaration.json', declaration)
    verify_declaration(reader)
    return cm.digest(declaration)


# Evidence pinned before the A255 training run. D is never retrained.
FROZEN_D = {
    'declaration.json': 'edfa6816161e63437ef9e616235458583e5cc521170ca9041aa82ed14126a3db',
    'D-admission.json': 'a0d710d5efdc65ac56248dec36bc86bd568df99e3050b20b83e34b21b0e6ac59',
    'D-result.json': '0aa856a096c80c726d8e9b16f911d3928bbe76b79743a9e0fc3f9bc01b4df553',
    'D-model.json': 'e7caed217039cc7d367ebd033941476bbc110a39e7f914174f7cf5d5d6f91ee9',
}


def prepare_axon(reader, previous, binary, commits):
    sealed = previous / 'sealed'
    verify_seal(sealed, read(sealed / 'commitment.json'))
    verify_declaration(previous)
    for name, value in FROZEN_D.items():
        cm.require(sha(previous / name) == value, 'different frozen comparator')
    for suffix in ('admission', 'result'):
        cm.require(not (previous / ('A-'+suffix+'.json')).exists(), 'prior axon release')
    parent = read(previous / 'declaration.json')
    cm.require(parent['name'] == 'C8R' and cm.valid_id(binary), 'wrong predecessor')
    reader.mkdir(mode=0o700)
    (reader / 'sealed').symlink_to(sealed.resolve(), target_is_directory=True)
    declaration = dict(parent, name='C8S', frozen=FROZEN_D, dendrite=parent,
                       time=time.time(), binary=binary, commits=commits,
                       allocation='single new axon fit on known C8, prior frozen C8R-D; no redraw or tuning',
                       reader_versions={p.name: sha(p) for p in Path(__file__).parent.glob('*.py')})
    write(reader / 'declaration.json', declaration)
    verify_declaration(reader)
    return cm.digest(declaration)


def version_for(declaration, method):
    if declaration.get('name') == 'C8S' and method == 'D':
        return declaration['dendrite']
    return declaration

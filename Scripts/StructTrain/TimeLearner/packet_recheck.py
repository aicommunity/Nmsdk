"""A new version on the known C8 target. Never draw or change any stimulus."""
from pathlib import Path
import time
from . import common_temporal_comparison as cm
from .common_temporal_allocation import verify_seal
from .packet_project_reader import read
from .packet_project_worker import sha, write


def verify_declaration(reader):
    decl = read(reader / 'declaration.json')
    original = read(reader / 'sealed/allocation.json')['declaration']
    if decl.get('name') != 'C8R':
        cm.require(original == decl, 'protocol differs from commitment')
        return
    commitment = read(reader / 'sealed/commitment.json')
    cm.require(original['name'] == 'C8' and cm.digest(original) == commitment['declaration']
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
    cm.require(parent['name'] == 'C8' and cm.valid_id(binary), 'wrong predecessor')
    reader.mkdir(mode=0o700)
    # Only the reader can follow this link. Archive writers must explicitly
    # omit it until both models have finished the independent panel.
    (reader / 'sealed').symlink_to(sealed.resolve(), target_is_directory=True)
    declaration = dict(parent, name='C8R', prior_commitment=commitment, known_target=True,
                       time=time.time(), binary=binary, commits=commits,
                       allocation='reuse original C8. No redraw or parameter changes.',
                       reader_versions={p.name: sha(p) for p in Path(__file__).parent.glob('*.py')})
    write(reader / 'declaration.json', declaration)
    verify_declaration(reader)
    return cm.digest(declaration)

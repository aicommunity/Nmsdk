"""Produce a single CMake script for checking the Windows Developer consumer host."""
import argparse
import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
RECIPE = 'c2c458e6d0d01de6bd33d1b31a6ec1151265d6fe5b417547446dac9a11ea2fa8'
DRIVER = 'c0be696848f422d6c716da32e06e7b4420a70f4708d728352c579c7eec589cda'


def checked(path, expected):
    value = path.read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(value).hexdigest() != expected:
        raise ValueError(f'Unexpected Developer source: {path.name}')
    return value.decode('utf-8')


def render(here=HERE):
    # Derive the probe from the checked recipient, never from the producer profile.
    recipe = json.loads(checked(here / 'recipe.json', RECIPE))
    driver = checked(here.parent / 'SDK/Windows.cmake', DRIVER)
    recipient = {key: recipe[key] for key in ('msvc', 'sdk', 'tools', 'system')}
    target = recipe['targets']['NeuroModelerConsole']
    recipient.update(flags=target['flags'], link=target['link'])
    source = (here / 'CheckDeveloper.in').read_text('utf-8')
    return (driver + '\nset(recipe [==[' + json.dumps(recipient, sort_keys=True) +
            ']==])\nset(approved "' + RECIPE + '")\n' + source).encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='New CheckDeveloper.cmake path')
    output = parser.parse_args().output
    body = render()
    with output.open('xb') as stream:
        stream.write(body)
    print(hashlib.sha256(body).hexdigest(), output.name)


if __name__ == '__main__':
    main()

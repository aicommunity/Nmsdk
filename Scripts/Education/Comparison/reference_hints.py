"""Verify the Russian editor descriptions against NArticleNeuron declarations."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
CORE = ROOT / 'Libraries/Nmsdk-PulseLib/Core'
RU = ROOT / 'Bin/ClDesc/PulseLibrary/ru-RU'


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def check():
    source = (CORE / 'NArticleNeuron.h').read_text(encoding='utf8')
    library = (CORE / 'NPulseLibrary.cpp').read_bytes().decode('ascii', errors='replace')
    variants = re.findall(r'UploadClass\("([a-zA-Z0-9_]*ArticleNeuron\w*)"', library)
    files = sorted(RU.glob('NArticleNeuron*.xml'))
    require(sorted(variants) == [p.stem for p in files] and len(files) == 4, variants)
    declarations = re.findall(
        r'UProperty<.+?,NArticleNeuron,([^>]+)>\s+(\w+)\{"(\w+)",this([^}]*)\}', source)
    require(len(declarations) == source.count('UProperty<'), 'unparsed declaration')
    names = set()
    params = set()
    for flags, name, key, tail in declarations:
        require(name == key and name not in names, name)
        names.add(name)
        if 'ptPubParameter' in flags:
            params.add(name)
            require('NArticleNeuron::changed<' in tail, name)
            require(f'values.{name}={name}.GetData();' in source, name)
            require(f'{name}=defaults.{name};' in source, name)
        else:
            require('ptPubState' in flags, name)
    require(len(names) == 64 and len(params) == 46, (len(names), len(params)))
    common = {}
    for path in files:
        doc = ET.parse(path)
        require(doc.findtext('ClassName') == path.stem, path)
        properties = doc.findall('Properties/*')
        tags = [x.tag for x in properties]
        require(len(tags) == len(names) and set(tags) == names, (path, names ^ set(tags)))
        for prop in properties:
            for tag in ('Header', 'Description'):
                key = prop.tag, tag
                text = prop.findtext(tag, '').strip()
                require(re.search('[а-яА-ЯёЁ]', text), (path, key))
                require(common.setdefault(key, text) == text, (path, key))
    for name, tokens in {
        'Ns': ['65536'], 'Nd': ['65536'], 'Nsyn': ['65536'], 'Substeps': ['65536'],
        'Mode': ['Ns = 1', 'Nd = 0', 'SomaResistance = 0', 'ZeroInitialChannels'],
        'Input': ['PulseAmplitude', 'SynapseSites', 'Nsyn', 'ReturnInput'],
        'SynapseSites': ['Nsyn', 'Nd + Ns', 'минус'],
        'DendriteFeedbackDepth': ['ModelVariant', 'Nd'],
        'UseInitialPotential': ['ZeroInitialChannels'],
        'MaskInhibitionCoefficients': ['Nsyn', 'SynapseSites'],
        'Signal': ['IaF', 'OutputAmplitude'],
    }.items():
        for token in tokens:
            require(token in common[name, 'Description'], (name, token))
    print(f'{len(files)} classes, {len(params)} parameters, {len(names)-len(params)} states, '
          f'{len(names)*len(files)} descriptions verified')


if __name__ == '__main__':
    check()

"""Read the three project documents used by the desktop save/reopen trials.

Compare component paths and classes, ordered nodes, a multiset of typed port
connections and parameter values independently. Do not equate a successful
reopen with an identical model or a numerical result.
"""
from __future__ import annotations

from collections import Counter
import math
import re
import xml.etree.ElementTree as ET

from layout import digest, document, require


def xml(raw):
    require(0 < len(raw) <= 32*1024**2 and b'<!' not in raw and b'\x00' not in raw,
            'Invalid project XML')
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        # Legacy project names in MC-Muscles use Windows-1251.
        text = raw.decode('cp1251')
    # RDK names channels by number. Adapt numeric tags in parser memory only.
    return ET.fromstring(re.sub(r'<(/?)(\d+)([> /])', r'<\1ch\2\3', text))


# Scalar names observed in these specific 64-bit Windows/Linux editions.
TYPES = {'d': 'double', 'b': 'bool', 'i': 'int', 'j': 'unsigned int', 'x': '__int64',
         'm': 'unsigned __int64', 'MVector<d>': 'MVector<double>',
         'MDMatrix<d>': 'MDMatrix<double>', 'MDMatrix<i>': 'MDMatrix<int>'}


def value(node):
    """Ignore property masks, retain type, dimensions, string content and nested values."""
    attributes = {k: v for k, v in node.attrib.items() if k not in ('IoType', 'PType')}
    for key in ('Type', 'elemType'):
        if key in attributes:
            attributes[key] = TYPES.get(attributes[key], attributes[key])
    text = node.text or ''
    if attributes.get('Type') in ('double', 'MVector<double>', 'MDMatrix<double>') or (
            attributes.get('Type') == 'simplevector' and attributes.get('elemType') == 'double'):
        # Old scalar fields use a decimal comma. Do not treat it as a vector delimiter.
        if attributes.get('Type') == 'double' and re.fullmatch(r'[+-]?\d+,\d+(?:[Ee][+-]?\d+)?', text.strip()):
            text = text.replace(',', '.')
        text = tuple(float(v) for v in text.split())
        require(all(math.isfinite(v) for v in text), 'Nonfinite floating point parameter')
    elif attributes.get('Type') not in ('std::string', 'string'):
        text = ' '.join(text.split())
    return tuple(sorted(attributes.items())), text, tuple((x.tag, value(x)) for x in node)


def numeric_changes(before, after, keys):
    """Separate text or shape changes from differences in comparable double values."""
    maximum = 0.0
    count, other = 0, []
    for key in keys:
        a, b = before[key], after[key]
        if (a[0] != b[0] or a[2] != b[2] or not isinstance(a[1], tuple)
                or not isinstance(b[1], tuple) or len(a[1]) != len(b[1])):
            other.append(key)
            continue
        for x, y in zip(a[1], b[1]):
            if x != y:
                count += 1
                scale = max(abs(x), abs(y))
                maximum = max(maximum, abs(x-y)/scale if x*y >= 0 else abs(x/scale-y/scale))
    return dict(numbers=count, maxRelative=maximum, other=other)


def structure(top, expected):
    require(top.tag == expected and len(top) == 1, 'Expected one project root')
    classes, parameters, links = {}, {}, []

    def add(node, parent):
        name = parent + node.tag
        require(name not in classes and node.get('Class'), 'Missing class or duplicate component ' + name)
        classes[name] = node.get('Class')
        for field in node.findall('Parameters/*'):
            key = name + '/' + field.tag
            require(key not in parameters, 'Duplicate property ' + key)
            parameters[key] = value(field)
        for group in node.findall('Links'):
            require(int(group.get('Size')) == len(group), 'Wrong group count')
            for link in group:
                require(len(link) > 1 and link[0].tag == 'Item' and all(c.tag == 'Connector' for c in link[1:]),
                        'Malformed link')

                def port(item):
                    require(item.get('Name') and item.get('Index') is not None, 'Unnamed port')
                    return name, item.text or '', item.get('Name'), int(item.get('Index'))

                links.extend((port(link[0]), port(connector)) for connector in link[1:])
        for child in node.findall('Components/*'):
            add(child, name + '.')

    add(top[0], '')
    require(sum('Class' in n.attrib for n in top.iter()) == len(classes), 'Misplaced class')
    require(sum(len(link)-1 for group in top.iter('Links') for link in group) == len(links), 'Misplaced link')
    return classes, parameters, links


def read(files, ini):
    root = xml(files[ini])
    require(root.tag == 'Project' and root.findtext('MultiGeneral/NumEngines', '1') == '1',
            'Expected one channel')
    channel = root.find('Channels/ch00') if root.find('Channels') is not None else root.find('General')
    require(channel is not None, 'Missing channel')

    def referenced(tag, kind):
        name = channel.findtext(tag, '')
        require(re.fullmatch(r'[A-Za-z0-9_-]+\.xml', name) and name in files, 'Missing ' + tag)
        return structure(xml(files[name]), kind)

    nodes, defaults, links = referenced('ModelFileName', 'Save')
    configured, parameters, _ = referenced('ParametersFileName', 'SaveProperties')
    return dict(nodes=nodes, defaults=defaults, configured=configured, parameters=parameters,
                links=links, frequency=channel.findtext('GlobalTimeStep'))


def evidence(model):
    return dict(nodes=len(model['nodes']), links=len(model['links']), parameters=len(model['parameters']),
                shape=digest(document(model['nodes'])), order=digest(document(list(model['nodes']))),
                bindings=digest(document(sorted(model['links']))),
                values=digest(document(model['parameters'])), frequency=model['frequency'],
                sameNodes=model['configured'] == model['nodes'], sameValues=model['defaults'] == model['parameters'])


def compare(before, after):
    result = {}
    for key in ('nodes', 'defaults', 'configured', 'parameters'):
        a, b = before[key], after[key]
        result[key] = dict(added=sorted(b.keys()-a.keys()), removed=sorted(a.keys()-b.keys()),
                           changed=sorted(k for k in a.keys() & b.keys() if a[k] != b[k]))
    x, y = Counter(before['links']), Counter(after['links'])
    result['links'] = dict(added=sorted((y-x).elements()), removed=sorted((x-y).elements()))
    result['nodeOrderEqual'] = list(before['nodes']) == list(after['nodes'])
    result['linkOrderEqual'] = before['links'] == after['links']
    result['frequencyEqual'] = before['frequency'] == after['frequency']
    return result

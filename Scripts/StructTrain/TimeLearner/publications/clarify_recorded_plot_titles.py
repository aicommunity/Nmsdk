"""Change one archived SVG title without changing any recorded plot paths."""
import argparse
import hashlib
import json
from pathlib import Path
from lxml import etree


def clarify(source, output, expected_sha256, title):
    source=Path(source).resolve(strict=True);output=Path(output).absolute()
    if output.exists() or output.is_symlink() or output==source:
        raise ValueError('Fresh external SVG output required')
    if any((p/'.git').exists() for p in output.parents):
        raise ValueError('SVG output must remain outside Git')
    raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected_sha256:raise ValueError('Original SVG identity changed')
    root=etree.fromstring(raw);ns={'s':'http://www.w3.org/2000/svg'}
    paths=root.xpath('//s:path/@d',namespaces=ns)
    matches=[node for node in root.xpath('//s:text',namespaces=ns)
             if (node.text or '').startswith('Двухвходовая')]
    if len(matches)!=1 or not title.strip():raise ValueError('Exactly one known original title required')
    node=matches[0];node.text=title
    transform=node.get('transform','')
    import re
    match=re.fullmatch(r'translate\([^ ]+ ([^)]+)\)',transform)
    if not match:raise ValueError('Known translated title position required')
    node.attrib.pop('transform');node.set('x','228.6');node.set('y',match[1]);node.set('text-anchor','middle')
    if root.xpath('//s:path/@d',namespaces=ns)!=paths:raise ValueError('Scientific SVG paths changed')
    changed=etree.tostring(root,encoding='utf-8')
    with output.open('xb')as stream:stream.write(changed)
    return dict(source_sha256=expected_sha256,output_sha256=hashlib.sha256(changed).hexdigest(),
                change='title text and alignment only',all_SVG_paths_unchanged=True,new_measurements=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('input','output','expected-sha256','title'):p.add_argument('--'+name,required=True)
    args=p.parse_args();print(json.dumps(clarify(args.input,args.output,args.expected_sha256,args.title),indent=2))


if __name__=='__main__':main()

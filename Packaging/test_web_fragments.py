"""Offline checks for all seven web section combinations, with public dictionaries."""
from html.parser import HTMLParser
from itertools import product
from pathlib import Path
import posixpath
import re
import sys
import unittest
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / 'Scripts/Distribution')]
try:
    import public_profile as profile
    from web_fragments import split
    from web_parts import expand
finally:
    del sys.path[:2]


def public_files():
    policy = profile.read_policy()

    def read(key):
        data = profile.verified_file(ROOT, key).read_bytes().replace(b'\r\n', b'\n')
        expected = policy['inputs'].get(key, policy['assets'].get(key))
        profile.need(profile.digest(data) == expected, 'Changed input: ' + key)
        return data

    generated = profile.dictionaries(policy, read)
    qrc = 'App/ResearchPortal/Portal.qrc'
    xml = read(qrc)
    profile.verify_qrc(qrc, xml, policy['assets'])
    result = {}
    for entry in ET.fromstring(xml).iter('file'):
        key = posixpath.normpath(posixpath.join(posixpath.dirname(qrc), entry.text))
        data = generated[key] if key in generated else read(key)
        profile.need(profile.digest(data) == policy['assets'][key], 'Wrong public edition: ' + key)
        result[entry.attrib['alias']] = data
    return result


class Page(HTMLParser):
    """Check all nodes, including initially hidden controls and dialogs."""

    def __init__(self, source):
        super().__init__()
        self.ids, self.refs, self.pages = [], set(), set()
        self.menu, self.links, self.assets, self.stack = [], set(), set(), []
        self.headings = []
        self.page = None
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if 'id' in d:
            self.ids.append(d['id'])
        if 'page' in d.get('class', '').split():
            self.pages.add(d['id'])
            self.page = (d['id'], len(self.stack))
        if tag == 'h1' and self.page:
            self.headings.append(self.page[0])
        for key in ('for', 'list', 'form', 'aria-controls', 'aria-labelledby', 'aria-describedby',
                    'aria-owns', 'aria-details'):
            self.refs.update(d.get(key, '').split())
        if tag == 'a' and d['href'].startswith('#'):
            target = re.split(r'[/?]', d['href'][1:])[0]
            self.links.add(target)
            if 'nav' in self.stack:
                self.menu.append(target)
        if tag in ('link', 'script'):
            self.assets.add(d['href' if tag == 'link' else 'src'].removeprefix('/'))
        if tag not in 'area base br col embed hr img input link meta param source track wbr'.split():
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if not self.stack or self.stack.pop() != tag:
            raise AssertionError(f'Unbalanced </{tag}> at {self.getpos()}')
        if self.page and len(self.stack) == self.page[1]:
            self.page = None


class WebFragments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = public_files()
        cls.parts = split(cls.source)
        cls.files = {g + '/' + name: data for g, items in cls.parts.items() for name, data in items.items()}

    def variants(self):
        for course, publications, control in list(product((False, True), repeat=3))[1:]:
            groups = {'portal'}
            if course:
                groups.add('course')
            if publications:
                groups.add('publications')
            if control:
                groups.add('control')
            docs = {name: expand(self.files, data, groups).decode()
                    for g in groups for name, data in self.parts[g].items() if not name.endswith('.part')}
            yield groups, docs, Page(docs['index.html'])

    def test_navigation_and_accessibility(self):
        for groups, docs, html in self.variants():
            with self.subTest(groups=groups):
                course = 'course' in groups
                papers = 'publications' in groups
                control = 'control' in groups
                pages = {'help', 'components'}
                if papers:
                    pages.update(('research', 'fig5', 'fig5-signals', 'iris2022'))
                if control:
                    pages.update(('control', 'servers'))
                if course:
                    pages.add('course')
                self.assertEqual(html.pages, pages)
                self.assertCountEqual(html.headings, pages)
                self.assertEqual(html.menu, [key for key in ('course', 'fig5', 'help', 'control') if key in pages])
                self.assertEqual(html.links - pages - {'main'}, set())
                self.assertEqual(html.stack, [])
                self.assertEqual(len(html.ids), len(set(html.ids)))
                self.assertEqual(html.refs - set(html.ids), set())
                for key, present in {
                        'guideFig5': papers, 'papers': papers, 'archiveResults': papers, 'reset': papers,
                        'courseArchive': course, 'dispatch': control, 'archiveOnly': control,
                        'irisLive': papers and control, 'courseServer': course and control,
                        'signalPractice': course and control, 'signalsCourse': course and papers,
                        'courseIris': course and papers, 'goCourse': course and papers}.items():
                    self.assertEqual(key in html.ids, present, key)
                self.assertEqual('fig5-archive' in docs['guide.js'], papers)

    def test_dependencies(self):
        # A dormant import of an absent package also counts as a dependency.
        # The component reader concatenates its prefix and dictionary names.
        assets = re.compile(r"""['"]\.?/([a-zA-Z0-9_./-]+\.(?:js|css|json))['"]""")
        for groups, docs, html in self.variants():
            with self.subTest(groups=groups):
                js = '\n'.join(text for path, text in docs.items() if path.endswith('.js'))
                dependencies = set(assets.findall(js)) | html.assets
                self.assertEqual(docs.keys() - dependencies,
                                 {'index.html', *('components/' + key for key in profile.DOCS)})
                self.assertEqual(dependencies - docs.keys(), {'archive/Fig5.json', 'archive/Iris2022.json'}
                                 if {'course', 'publications'} & groups else {'archive/Fig5.json'})
                self.assertEqual('/api/' in js, 'control' in groups)
                self.assertEqual('/api/iris2022' in js, {'control', 'publications'} <= groups)
                if 'control' in groups:
                    self.assertIn("if(dispatchEnabled) {\n  import('./dispatch.js')", docs['portal.js'])
                    self.assertEqual("import('./course.js')" in docs['network.js'], 'course' in groups)
                    self.assertEqual('practice.issued(' in docs['dispatch.js'], 'course' in groups)
                if 'course' in groups:
                    self.assertIn('filter(x=>!x.section || $(x.section))', docs['course.js'])
                    self.assertIn("&& $('papers')) entry.append", docs['course.js'])
                    self.assertIn("$('fig5-signals') ? link(", docs['course.js'])

    def test_preserve_public_files(self):
        self.assertEqual(split(dict(reversed(list(self.source.items())))), self.parts)
        # When all optional bodies are present, unedited modules must
        # reassemble byte for byte, including the two public dictionaries.
        for group, items in self.parts.items():
            for name, data in items.items():
                if name in self.source and name not in ('index.html', 'portal.js', 'course.js'):
                    self.assertEqual(profile.digest(expand(self.files, data, self.parts)),
                                     profile.digest(self.source[name]), group + '/' + name)

    def test_anchor_drift(self):
        for name, marker in (
                ('index.html', '  <div id="papers"'),
                ('portal.js', 'function openServers()'),
                ('portal.css', '.signalNext{'),
                ('guide.js', "  if(name===archive"),
                ('course.js', 'const links=topic.links.map('),
                ('iris.js', 'async function initialize()'),
                ('dispatch.js', '    practice.observe(response.queue,response.runs);'),
                ('network.js', "async function request(server='')")):
            token = marker.encode()
            data = self.source[name]
            self.assertEqual(data.count(token), 1)
            for change in (b'', token * 2):
                with self.subTest(name=name, copies=len(change) // len(token)):
                    with self.assertRaisesRegex(ValueError, re.escape(name)):
                        split({**self.source, name: data.replace(token, change)})


if __name__ == '__main__':
    unittest.main()

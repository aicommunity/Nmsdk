"""Exercise the production HTML index with one real archived native observation."""
from copy import deepcopy
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from urllib.parse import unquote

from ..native_evidence import EvidenceError
from ..publications.plot_algorithm_trials import _index


class SourceLinks(HTMLParser):
    def __init__(self):
        super().__init__();self.href=None;self.observations=[]

    def handle_starttag(self, tag, attrs):
        if tag == 'a':self.href=dict(attrs).get('href')

    def handle_endtag(self, tag):
        if tag == 'a':self.href=None

    def handle_data(self, text):
        if text == 'Исходное наблюдение':self.observations.append(self.href)


class ScientificTrialSourceLinks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=Path(os.environ['TIMELEARNER_TRIAL_FIGURE_REPORT']).resolve(strict=True)
        manifest=json.loads((cls.fixture/'figures-cadence/manifest.json').read_bytes())
        cls.row=manifest['figures'][0]
        cls.raw=(cls.fixture/'prepared-cadence'/cls.row['source_observation']['path']).read_bytes()

    def prepare(self, root, *, nested):
        source=root/'prepared with # and spaces' if nested else root
        output=root/'figures';output.mkdir()
        target=source/self.row['source_observation']['path'];target.parent.mkdir(parents=True)
        target.write_bytes(self.raw)
        return source,output,target

    def link(self, output):
        parser=SourceLinks();parser.feed((output/'index.html').read_text('utf8'))
        self.assertEqual(len(parser.observations),1)
        return parser.observations[0]

    def test_nested_preparation_links_to_the_actual_archived_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            source,output,target=self.prepare(Path(temporary),nested=True)
            row=deepcopy(self.row);_index(output,[row],observation_root=source)
            href=self.link(output)
            self.assertIn('%23',href);self.assertIn('%20',href)
            resolved=(output/unquote(href)).resolve(strict=True)
            self.assertEqual(resolved,target.resolve())
            self.assertEqual(resolved.read_bytes(),self.raw)
            self.assertEqual(row,self.row)

    def test_link_survives_relocation_of_the_complete_report_tree(self):
        with tempfile.TemporaryDirectory() as temporary:
            parent=Path(temporary);root=parent/'original';root.mkdir()
            source,output,_=self.prepare(root,nested=True)
            _index(output,[self.row],observation_root=source)
            moved=parent/'relocated';shutil.copytree(root,moved)
            self.assertEqual((moved/'figures'/unquote(self.link(moved/'figures'))).read_bytes(),self.raw)

    def test_changed_source_is_refused_instead_of_publishing_a_stale_link(self):
        with tempfile.TemporaryDirectory() as temporary:
            source,output,target=self.prepare(Path(temporary),nested=False)
            target.write_bytes(self.raw+b' ')
            with self.assertRaisesRegex(EvidenceError,'figure_observation_bytes_changed'):
                _index(output,[self.row])
            self.assertFalse((output/'index.html').exists())

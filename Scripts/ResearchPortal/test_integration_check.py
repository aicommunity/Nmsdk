"""Synthetic Git graphs, independent of the operator's branches and origin."""
import copy
from pathlib import Path
import tempfile
import unittest

from integration_check import BRANCH, SOURCES, git, verify, validate


class HandoffTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        module = self.root / "Lib"
        module.mkdir()
        self.repos = {".": True, "Lib": True, "Fixed": False}
        for repo in (self.root, module):
            git(repo, "init", "-q")
            git(repo, "config", "user.name", "Integration test")
            git(repo, "config", "user.email", "test@example.invalid")
        self.base = self.commit(module)
        self.tip = self.commit(module, self.base)
        self.merged = self.commit(module, self.base, self.tip)
        self.target = self.parent(self.base)
        self.source = self.parent(self.tip, self.target)
        self.result = self.parent(self.merged, self.target, self.source)

    def commit(self, repo, *parents):
        tree = git(repo, "write-tree")
        flags = [x for p in parents for x in ("-p", p)]
        return git(repo, "commit-tree", tree, *flags, "-m", "fixture")

    def parent(self, oid, *parents):
        for path, pin in (("Lib", oid), ("Fixed", self.base)):
            git(self.root, "update-index", "--add", "--cacheinfo", f"160000,{pin},{path}")
        return self.commit(self.root, *parents)

    def fixture(self, target="develop2"):
        source = SOURCES[target]
        old = {".": {source: self.source, target: self.target},
               "Lib": {source: self.tip, target: self.base},
               "Fixed": {"develop2": self.base, "master": self.base}}
        after = copy.deepcopy(old)
        after["."][target] = self.result
        after["Lib"][target] = self.merged
        return dict(target=target, tips=old), after

    def test_both_targets(self):
        for target in SOURCES:
            verify(self.root, *self.fixture(target), self.repos)

    def test_refuse_source_move_fast_forward_or_wrong_parents(self):
        for key, name, value in (("Lib", BRANCH, self.base), ("Lib", "develop2", self.tip),
                                 (".", "develop2", self.parent(self.merged, self.source, self.target)),
                                 ("Fixed", "master", self.tip)):
            before, after = self.fixture()
            after[key][name] = value
            with self.assertRaises(ValueError):
                verify(self.root, before, after, self.repos)

    def test_refuse_stale_pin_or_content_change(self):
        before, after = self.fixture()
        after["."]["develop2"] = self.parent(self.base, self.target, self.source)
        with self.assertRaisesRegex(ValueError, "exact submodule"):
            verify(self.root, before, after, self.repos)
        (self.root / "extra").write_bytes(b"unexpected change")
        git(self.root, "add", "extra")
        after["."]["develop2"] = self.parent(self.merged, self.target, self.source)
        with self.assertRaisesRegex(ValueError, "merge delta"):
            verify(self.root, before, after, self.repos)

    def test_refuse_mismatched_origin_before_merge(self):
        before, _ = self.fixture()
        before["tips"]["Lib"][BRANCH] = self.merged
        with self.assertRaisesRegex(ValueError, "Nmsdk pins"):
            validate(self.root, before, self.repos)

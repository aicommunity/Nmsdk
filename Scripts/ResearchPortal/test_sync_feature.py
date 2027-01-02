"""Use disposable repositories. Git transport is limited to the local filesystem."""
from contextlib import ExitStack, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import sync_feature as sync
from progress import git


MODULES = ("Bin", "Rdk", "Libraries/Nmsdk-PulseLib")
INACTIVE = "Libraries/Inactive"
DEST = ".git/test-origin"


def pin(root, path, revision):
    git(root, "update-index", "--add", "--cacheinfo", f"160000,{revision},{path}")


def fixture(root):
    repos = []
    for path in (*MODULES, INACTIVE, "."):
        repo = root / path
        repo.mkdir(parents=True, exist_ok=True)
        git(repo, "init", "-q", "-b", "develop2")
        if path == ".":
            for item in repos:
                pin(root, item["path"], item["base"])
        git(repo, "commit", "-qm", "base " + path, "--allow-empty")
        base = git(repo, "rev-parse", "develop2")
        repos.append(dict(path=path, base=base, master=base, active=path != INACTIVE))
        if path == INACTIVE:
            continue
        git(repo, "init", "-q", "--bare", DEST)
        git(repo, "remote", "add", "origin", DEST)
        git(repo, "push", "-q", "origin", f"{base}:{sync.REF}")
        git(repo, "checkout", "-qb", sync.BRANCH)
        if path == ".":
            for module in MODULES:
                pin(root, module, git(root / module, "rev-parse", sync.REF))
            doc = root / sync.BASELINE
            doc.parent.mkdir(parents=True)
            data = dict(schema=1, base="develop2", branch=sync.BRANCH, repositories=[repos[-1], *repos[:-1]])
            doc.write_text(json.dumps(data), encoding="utf-8")
            git(root, "add", sync.BASELINE)
        git(repo, "commit", "-qm", "integrated", "--allow-empty")
        git(repo, "tag", "-a", "private", "-m", "private")
        git(repo, "config", "push.followTags", "true")
        git(repo, "checkout", "-qb", "task/unmerged")
        git(repo, "commit", "-qm", "do not push", "--allow-empty")
    return base


@unittest.skipUnless(shutil.which("git"), "requires Git for temporary local repositories")
class SyncFeature(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_ALLOW_PROTOCOL="file", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                   GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="test@example.invalid",
                   GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="test@example.invalid")
        stack = ExitStack()
        cls.addClassCleanup(stack.close)
        stack.enter_context(patch.dict(os.environ, env, clear=True))
        cls.seed = Path(stack.enter_context(TemporaryDirectory())) / "seed"
        stack.enter_context(patch.object(sync, "BASE", fixture(cls.seed)))
        stack.enter_context(redirect_stdout(StringIO()))

    def setUp(self):
        copy = TemporaryDirectory()
        self.addCleanup(copy.cleanup)
        self.root = Path(copy.name) / "work"
        shutil.copytree(self.seed, self.root)

    def test_explicit_push_only_feature_and_verify_before_root(self):
        first = git(self.root / "Bin", "rev-parse", sync.REF)
        remote = sync.remote

        def verify(repo):
            output = remote(repo)
            if repo.name == "Bin" and output == first:
                raise ValueError("lost confirmation")
            return output

        with patch.object(sync, "ROOT", self.root), patch.object(sys, "argv", ["sync_feature.py"]), \
                patch.object(sync, "git", wraps=git) as calls:
            self.assertEqual(sync.main(), 2)
            self.assertFalse(any(c.args[1] == "push" for c in calls.call_args_list))
            with patch.object(sync, "remote", verify), self.assertRaisesRegex(ValueError, "lost confirmation"):
                sync.sync(self.root, True)
            self.assertEqual(remote(self.root), sync.BASE)
            self.assertEqual(remote(self.root / "Bin"), first)
            sys.argv.append("--push")
            self.assertEqual(sync.main(), 0)
            writes = [c.args[0] for c in calls.call_args_list if c.args[1] == "push" and "--dry-run" not in c.args]
            self.assertEqual(len(writes), 4)
            self.assertEqual(writes[-1], self.root)
            for path in (*MODULES, "."):
                repo = self.root / path
                self.assertEqual(git(repo, "ls-remote", "--refs", "origin"),
                                 git(repo, "rev-parse", sync.REF) + "\t" + sync.REF)
                self.assertEqual(git(repo, "branch", "--show-current"), "task/unmerged")
            calls.reset_mock()
            self.assertEqual(sync.main(), 0)
            self.assertFalse(any(c.args[1] == "push" for c in calls.call_args_list))

    def test_pin_mismatch_precedes_all_remote_access(self):
        git(self.root / "Bin", "update-ref", sync.REF, "task/unmerged")
        with patch.object(sync, "remote") as remote, self.assertRaisesRegex(ValueError, "gitlink"):
            sync.sync(self.root, True)
        remote.assert_not_called()

    def test_unavailable_root_branch_prevents_all_writes(self):
        git(self.root / DEST, "update-ref", "-d", sync.REF)
        with self.assertRaisesRegex(ValueError, "missing"):
            sync.sync(self.root, True)
        self.assertEqual(sync.remote(self.root / "Bin"), git(self.root / "Bin", "rev-parse", "develop2"))

    def test_origin_ahead_prevents_all_writes(self):
        advanced = git(self.root, "rev-parse", "task/unmerged")
        git(self.root, "push", "-q", "origin", advanced + ":" + sync.REF)
        with self.assertRaisesRegex(ValueError, "ahead"):
            sync.sync(self.root, True)
        self.assertEqual(sync.remote(self.root / "Rdk"), git(self.root / "Rdk", "rev-parse", "develop2"))

    def test_different_push_destination(self):
        git(self.root / "Bin", "config", "remote.origin.pushurl", ".git/other")
        with patch.object(sync, "remote") as remote, self.assertRaisesRegex(ValueError, "one matching"):
            sync.sync(self.root, True)
        remote.assert_not_called()


if __name__ == "__main__":
    unittest.main()

"""Real temporary Git provenance fixtures; no model or numerical execution.

Protocol corruption wraps stdout of an actual private cat-file process. It
attests rejection/cleanup only, never success of a substituted Git response.
"""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from .. import owned_python_job as subject
from ..collector_provenance import _canonical, _frozen, _git_blob
from ..native_evidence import EvidenceError


def original_snapshot(root, commit):
    """The former per-file implementation, retained only as a test oracle."""
    root = _canonical(Path(root))
    environment = {**os.environ, 'GIT_NO_LAZY_FETCH': '1', 'GIT_OPTIONAL_LOCKS': '0'}
    def git(*args):
        return subprocess.check_output(['git', '-C', str(root), *args], env=environment,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    subject.require(git('rev-parse', 'HEAD').decode().strip() == commit and
        not git('status', '--porcelain', '--untracked-files=all', '--ignore-submodules=all').strip(),
        'owned_job_source_epoch_or_status')
    result = {}
    for path in sorted((root/'Scripts').rglob('*')):
        if path.is_dir() and not path.is_symlink():
            continue
        relative = path.relative_to(root).as_posix()
        raw, record = _frozen(path, 64*1024**2)
        git_raw, git_record = _git_blob(root, commit, relative, 64*1024**2)
        subject.require(raw == git_raw, 'owned_job_source_bytes_changed')
        result[relative] = {**record, 'git_blob': git_record['git_blob']}
    subject.require(result, 'owned_job_source_projection_empty')
    return {'root_commit': commit, 'files': result, 'SDK_gitlinks_materialized_or_verified': False,
            'scope': 'all materialized Scripts files only; not full SDK/build provenance'}


class ResponseFault:
    def __init__(self, stream, change=None, truncate=False, drop_separator=False, trailing=False):
        self.stream = stream
        self.change = change
        self.truncate = truncate
        self.drop_separator = drop_separator
        self.trailing = trailing
        self.remaining = None

    def readline(self, limit):
        header = self.stream.readline(limit)
        fields = header.split()
        if len(fields) == 3:
            self.remaining = int(fields[2])
        return self.change(header) if self.change else header

    def read(self, size):
        if self.truncate:
            # Return EOF one byte before the real body's declared end. The
            # remaining real process output is discarded only by cleanup.
            if self.remaining <= 1:
                return b''
            chunk = self.stream.read(min(size, self.remaining-1))
            self.remaining -= len(chunk)
            return chunk
        if self.drop_separator and self.remaining == 0:
            return b''
        chunk = self.stream.read(size)
        if not chunk and self.trailing:
            self.trailing = False
            return b'x'
        if self.remaining is not None:
            self.remaining -= len(chunk)
        return chunk

    def close(self):
        self.stream.close()


@unittest.skipUnless(shutil.which('git'), 'Real Git is required for source provenance fixtures')
class SourceSnapshotBatch(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.git('init', '--quiet', '--template=')
        self.git('config', 'user.name', 'Source snapshot fixture')
        self.git('config', 'user.email', 'source-snapshot-fixture@local.invalid')
        self.git('config', 'core.autocrlf', 'false')
        self.git('config', 'core.filemode', 'false')
        self.git('config', 'core.attributesFile', os.devnull)
        self.git('config', 'core.excludesFile', os.devnull)
        self.git('config', 'core.hooksPath', str(self.root/'.git'/'no-hooks'))
        self.git('config', 'commit.gpgsign', 'false')
        (self.root/'.gitattributes').write_bytes(b'* -text\n')
        (self.root/'.gitignore').write_bytes(b'Scripts/ignored-*\n')
        (self.root/'Scripts'/'nested space').mkdir(parents=True)
        self.binary = self.root/'Scripts'/'a-binary.bin'
        # Larger than ordinary pipe capacity, including NUL/LF and every byte.
        self.binary.write_bytes(bytes(range(256))*1024)
        (self.root/'Scripts'/'empty.py').write_bytes(b'')
        (self.root/'Scripts'/'nested space'/'unicode-данные.py').write_bytes('значение = 1\r\n'.encode())
        self.git('add', '--all')
        self.git('update-index', '--chmod=+x', 'Scripts/empty.py')
        self.commit = self.commit_all('Initial exact raw-byte fixture')

    def git(self, *arguments):
        return subprocess.check_output(['git', '-C', str(self.root), *arguments],
            stderr=subprocess.PIPE, env={**os.environ, 'GIT_NO_LAZY_FETCH': '1', 'GIT_OPTIONAL_LOCKS': '0'},
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))

    def commit_all(self, message):
        self.git('add', '--all')
        self.git('commit', '--quiet', '-m', message)
        return self.git('rev-parse', 'HEAD').decode().strip()

    def batch_processes(self, fault=None, before_start=None):
        real = subprocess.Popen
        calls, readers = [], []
        def start(arguments, *args, **kwargs):
            calls.append(list(arguments))
            batch = arguments[-2:] == ['cat-file', '--batch']
            if batch and before_start:
                before_start()
            process = real(arguments, *args, **kwargs)
            if batch:
                readers.append(process)
                self.assertEqual(kwargs['env']['GIT_NO_LAZY_FETCH'], '1')
                self.assertEqual(kwargs['env']['GIT_OPTIONAL_LOCKS'], '0')
                self.assertNotEqual(kwargs['stderr'], subprocess.PIPE)
                if fault:
                    process.stdout = fault(process.stdout)
            return process
        return patch.object(subject.subprocess, 'Popen', side_effect=start), calls, readers

    def assert_reaped(self, readers):
        self.assertEqual(len(readers), 1)
        self.assertIsNotNone(readers[0].poll())
        self.assertTrue(readers[0].stdin.closed)
        self.assertTrue(readers[0].stdout.stream.closed if isinstance(readers[0].stdout, ResponseFault)
                        else readers[0].stdout.closed)

    def test_identity_equals_original_for_binary_empty_unicode_and_executable_blob(self):
        expected = original_snapshot(self.root, self.commit)
        observed = subject._source_snapshot(self.root, self.commit)
        self.assertEqual(observed, expected)
        self.assertEqual(observed['files']['Scripts/a-binary.bin']['sha256'],
                         hashlib.sha256(self.binary.read_bytes()).hexdigest())
        self.assertFalse(observed['SDK_gitlinks_materialized_or_verified'])

    def test_one_tree_and_one_batch_process_replace_per_file_Git_processes(self):
        context, calls, readers = self.batch_processes()
        with context:
            subject._source_snapshot(self.root, self.commit)
        self.assertEqual(sum('ls-tree' in c for c in calls), 1)
        self.assertEqual(sum('cat-file' in c for c in calls), 1)
        self.assertEqual(sum(c[-2:] == ['rev-parse', 'HEAD'] for c in calls), 2)
        self.assertEqual(sum('status' in c for c in calls), 2)
        self.assert_reaped(readers)

    def test_sparse_unmaterialized_Git_blob_does_not_expand_the_original_scope(self):
        extra = self.root/'Scripts'/'unmaterialized.py'
        extra.write_bytes(b'not part of the materialized projection\n')
        self.commit = self.commit_all('Add sparse-only source')
        self.git('update-index', '--skip-worktree', 'Scripts/unmaterialized.py')
        extra.unlink()
        self.assertEqual(subject._source_snapshot(self.root, self.commit), original_snapshot(self.root, self.commit))
        self.assertNotIn('Scripts/unmaterialized.py', subject._source_snapshot(self.root, self.commit)['files'])

    def test_missing_real_loose_blob_is_rejected_without_lazy_fetch_and_reader_is_reaped(self):
        oid = self.git('rev-parse', self.commit+':Scripts/a-binary.bin').decode().strip()
        loose = self.root/'.git'/'objects'/oid[:2]/oid[2:]
        self.assertTrue(loose.is_file())
        context, _, readers = self.batch_processes(before_start=loose.unlink)
        with context, self.assertRaisesRegex(EvidenceError, 'collector_git_blob_missing'):
            subject._source_snapshot(self.root, self.commit)
        self.assert_reaped(readers)

    def test_truncated_real_batch_body_is_rejected_and_reader_is_reaped(self):
        context, _, readers = self.batch_processes(fault=lambda s: ResponseFault(s, truncate=True))
        with context, self.assertRaisesRegex(EvidenceError, 'collector_git_blob_size_changed'):
            subject._source_snapshot(self.root, self.commit)
        self.assert_reaped(readers)

    def test_missing_body_separator_is_rejected_and_reader_is_reaped(self):
        context, _, readers = self.batch_processes(fault=lambda s: ResponseFault(s, drop_separator=True))
        with context, self.assertRaisesRegex(EvidenceError, 'collector_git_blob_size_changed'):
            subject._source_snapshot(self.root, self.commit)
        self.assert_reaped(readers)

    def test_unsolicited_bytes_after_last_response_are_rejected_and_reader_is_reaped(self):
        context, _, readers = self.batch_processes(fault=lambda s: ResponseFault(s, trailing=True))
        with context, self.assertRaisesRegex(EvidenceError, 'collector_git_blob_size_changed'):
            subject._source_snapshot(self.root, self.commit)
        self.assert_reaped(readers)

    def test_wrong_header_oid_type_and_oversize_are_rejected_before_body_acceptance(self):
        changes = [
            (lambda h: b'0'*40+b' '+b' '.join(h.split()[1:])+b'\n', 'collector_git_regular_blob_required'),
            (lambda h: h.replace(b' blob ', b' tree ', 1), 'collector_git_regular_blob_required'),
            (lambda h: h.split()[0]+b' blob 67108865\n', 'collector_git_blob_size_budget'),
        ]
        for change, reason in changes:
            with self.subTest(reason=reason):
                context, _, readers = self.batch_processes(fault=lambda s: ResponseFault(s, change=change))
                with context, self.assertRaisesRegex(EvidenceError, reason):
                    subject._source_snapshot(self.root, self.commit)
                self.assert_reaped(readers)

    def test_Git_raw_byte_comparison_rejects_same_size_change_hidden_from_status(self):
        self.git('update-index', '--assume-unchanged', 'Scripts/a-binary.bin')
        changed = bytearray(self.binary.read_bytes());changed[0] ^= 1
        self.binary.write_bytes(changed)
        self.assertEqual(self.git('status', '--porcelain', '--untracked-files=all', '--ignore-submodules=all'), b'')
        with self.assertRaisesRegex(EvidenceError, 'owned_job_source_bytes_changed'):
            subject._source_snapshot(self.root, self.commit)

    def test_dirty_untracked_and_ignored_materialized_files_are_rejected(self):
        self.binary.write_bytes(b'changed')
        with self.assertRaisesRegex(EvidenceError, 'source_epoch_or_status'):
            subject._source_snapshot(self.root, self.commit)
        self.git('checkout', '--', 'Scripts/a-binary.bin')
        untracked = self.root/'Scripts'/'new.py';untracked.write_bytes(b'new')
        with self.assertRaisesRegex(EvidenceError, 'source_epoch_or_status'):
            subject._source_snapshot(self.root, self.commit)
        untracked.unlink()
        (self.root/'Scripts'/'ignored-new.py').write_bytes(b'ignored is still materialized source')
        with self.assertRaisesRegex(EvidenceError, 'collector_git_blob_missing'):
            subject._source_snapshot(self.root, self.commit)

    def test_ignored_namespace_addition_during_capture_is_rejected(self):
        frozen = subject._frozen
        added = self.root/'Scripts'/'ignored-late.py'
        def capture(path, maximum):
            result = frozen(path, maximum)
            if not added.exists():
                added.write_bytes(b'created after namespace enumeration')
            return result
        with patch.object(subject, '_frozen', side_effect=capture), \
             self.assertRaisesRegex(EvidenceError, 'owned_job_source_namespace_changed'):
            subject._source_snapshot(self.root, self.commit)

    def test_change_after_frozen_capture_is_rejected_by_final_status(self):
        frozen = subject._frozen
        def capture(path, maximum):
            result = frozen(path, maximum)
            if path == self.binary:
                path.write_bytes(result[0]+b'late change')
            return result
        with patch.object(subject, '_frozen', side_effect=capture), \
             self.assertRaisesRegex(EvidenceError, 'owned_job_source_epoch_or_status'):
            subject._source_snapshot(self.root, self.commit)

    def test_HEAD_change_during_capture_is_rejected_even_with_clean_final_worktree(self):
        frozen = subject._frozen
        changed = []
        def capture(path, maximum):
            result = frozen(path, maximum)
            if not changed:
                changed.append(True)
                (self.root/'epoch.txt').write_bytes(b'new source epoch outside Scripts')
                self.commit_all('Change HEAD while snapshot reader is alive')
            return result
        with patch.object(subject, '_frozen', side_effect=capture), \
             self.assertRaisesRegex(EvidenceError, 'owned_job_source_epoch_or_status'):
            subject._source_snapshot(self.root, self.commit)

    def test_real_materialized_symlink_is_rejected(self):
        link = self.root/'Scripts'/'link.py'
        try:
            link.symlink_to('empty.py')
        except (OSError, NotImplementedError) as error:
            self.skipTest('Native symlink creation unavailable: '+str(error))
        self.commit = self.commit_all('Record a disallowed source symlink')
        with self.assertRaisesRegex(EvidenceError, 'collector_symlink_path'):
            subject._source_snapshot(self.root, self.commit)

    def test_Git_symlink_mode_is_rejected_even_when_materialized_as_a_regular_file(self):
        self.git('config', 'core.symlinks', 'false')
        path = self.root/'Scripts'/'link-image';path.write_bytes(b'empty.py')
        oid = self.git('hash-object', '-w', str(path)).decode().strip()
        self.git('update-index', '--add', '--cacheinfo', '120000,'+oid+',Scripts/link-image')
        self.git('commit', '--quiet', '-m', 'Native Git symlink image without filesystem symlink')
        self.commit = self.git('rev-parse', 'HEAD').decode().strip()
        self.assertFalse(path.is_symlink())
        self.assertEqual(self.git('status', '--porcelain', '--untracked-files=all', '--ignore-submodules=all'), b'')
        with self.assertRaisesRegex(EvidenceError, 'collector_git_regular_blob_required'):
            subject._source_snapshot(self.root, self.commit)


if __name__ == '__main__':
    unittest.main()

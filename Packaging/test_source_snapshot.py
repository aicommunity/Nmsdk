"""Review the common source selection without Git, a compiler or an installer."""
import unittest
from unittest.mock import patch

import source_snapshot as snap


class SourceSnapshot(unittest.TestCase):
    def setUp(self):
        self.policy = snap.profile.read_policy()
        self.extra = snap.ALLOW.read_text(encoding='ascii').splitlines()

    def test_explicit_set_and_platform_files(self):
        paths = snap.selected(self.policy, self.extra)
        self.assertIn('App/ResearchPortal/PortalContent.cpp', paths)
        for file in ('Scripts/StructuralTraining/example_plots.py', 'Scripts/StructuralTraining/fig5_plots.py',
                     'Tests/Integration/ResearchPortal/ExamplePlots.h'):
            self.assertIn(file, paths)
        self.assertIn('Rdk/Core/System/Gcc/USharedMemoryLoader.gcc.cpp', paths)
        self.assertIn('Rdk/Deploy/Include/rdk_exceptions.win.cpp', paths)
        self.assertEqual({name for name in paths if name.startswith('Bin/')},
                         {name for name in self.policy['assets'] if name.startswith('Bin/')})

    def test_reject_one_platform_only_or_extra_input(self):
        for name in snap.REQUIRED:
            with self.assertRaises(ValueError):
                snap.selected(self.policy, [n for n in self.extra if n != name])
        for extra in ('Bin/local.xml', 'Bin/../private.txt', 'App/../local.txt',
                      'app/ResearchPortal/PortalContent.cpp', 'license.txt'):
            with self.assertRaises(ValueError):
                snap.selected(self.policy, sorted(self.extra + [extra]))

    def test_read_only_tracked_blobs(self):
        for mode, kind in [('120000', 'blob'), ('160000', 'commit')]:
            with self.assertRaises(ValueError):
                list(snap.blobs(snap.ROOT, {'x': (mode, kind, 'abc')}, ['x']))
        with patch.object(snap, 'git', return_value=b'abc blob 3\na\nb\n'):
            self.assertEqual(list(snap.blobs(snap.ROOT, {'x': ('100644', 'blob', 'abc')}, ['x'])),
                             [('x', b'a\nb')])
            with self.assertRaises(ValueError):
                list(snap.blobs(snap.ROOT, {'x': ('100644', 'blob', 'def')}, ['x']))

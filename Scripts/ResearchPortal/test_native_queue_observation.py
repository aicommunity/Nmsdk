"""A manual queue refresh must ignore a late response to an earlier poll."""
from contextlib import contextmanager
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from native_browser import NativeBrowser


class FreshObservation(unittest.TestCase):
    def setUp(self):
        self.target = "http://127.0.0.1:8000/api/runs"
        self.origin = {"pid": "31", "command": "private", "revision": "41", "amplitude": 1}
        self.row = dict(id="12", state="paused", initiatedBy="window", source=self.origin)
        self.browser = object.__new__(NativeBrowser)
        self.browser.session = SimpleNamespace(url=self.target[:-len("api/runs")])
        self.browser.page = self.page = Mock()
        self.browser.expect = self.browser._origin = self.browser._capture = Mock()
        self.page.expect_event = self.finish
        self.listener = None
        self.page.on.side_effect = self.register
        self.page.remove_listener.side_effect = self.unregister
        self.page.locator.return_value.click.side_effect = self.deliver
        self.previous = self.exchange([])
        self.fresh = self.exchange([self.row])

    def exchange(self, runs, method="GET", url=None):
        call = Mock(method=method, url=url or self.target)
        call.response.return_value.status = 200
        call.response.return_value.json.return_value = {"ok": True, "runs": runs}
        return call

    def register(self, event, callback):
        self.assertEqual(event, "request")
        self.listener = callback

    def unregister(self, event, callback):
        self.assertEqual(event, "request")
        self.assertIs(self.listener, callback)
        self.listener = None

    @contextmanager
    def finish(self, event, predicate):
        self.assertEqual(event, "requestfinished")
        self.accept = predicate
        self.event = SimpleNamespace()
        yield self.event

    def deliver(self):
        # The empty GET was already in flight when we pressed Refresh.
        self.assertFalse(self.accept(self.previous))
        for unrelated in (self.exchange([], "POST"), self.exchange([], url=self.target+"/12/result")):
            self.listener(unrelated)
            self.assertFalse(self.accept(unrelated))
        self.listener(self.fresh)
        self.assertTrue(self.accept(self.fresh))
        self.event.value = self.fresh

    def test_only_a_new_read_is_used(self):
        self.browser.observe("12", self.origin)
        self.previous.response.assert_not_called()
        self.fresh.response.assert_called_once()
        self.assertIsNone(self.listener)

    def test_inconsistent_new_read_fails_immediately(self):
        for rows in ([], [self.row, self.row], [dict(self.row, initiatedBy="browser")],
                     [dict(self.row, state="running")], [dict(self.row, source=dict(self.origin, pid="22"))]):
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, "Unexpected queue"):
                self.fresh = self.exchange(rows)
                self.browser.observe("12", self.origin)
            self.assertIsNone(self.listener)
        self.fresh = self.exchange([self.row])
        self.fresh.response.return_value.status = 503
        with self.assertRaisesRegex(ValueError, "refresh failed"):
            self.browser.observe("12", self.origin)
        self.assertIsNone(self.listener)

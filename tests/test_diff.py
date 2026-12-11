"""diff.py ve baseline.py testleri."""

import json
import os
import tempfile
import unittest

from portwatch import baseline
from portwatch.collect import Listener
from portwatch.diff import diff


class DiffTests(unittest.TestCase):
    def test_detects_opened_port(self):
        before = [Listener(port=22), Listener(port=80)]
        after = [Listener(port=22), Listener(port=80), Listener(port=8080)]
        change = diff(before, after)
        self.assertEqual([item.port for item in change.opened], [8080])
        self.assertEqual(change.closed, [])
        self.assertTrue(change.any)

    def test_detects_closed_port(self):
        before = [Listener(port=22), Listener(port=3000)]
        after = [Listener(port=22)]
        change = diff(before, after)
        self.assertEqual([item.port for item in change.closed], [3000])
        self.assertEqual(change.opened, [])

    def test_no_change(self):
        snapshot = [Listener(port=22), Listener(port=443)]
        change = diff(snapshot, snapshot)
        self.assertFalse(change.any)
        self.assertEqual(change.unchanged, 2)

    def test_process_change_is_not_a_port_change(self):
        before = [Listener(port=80, address="*", process="nginx", pid=1)]
        after = [Listener(port=80, address="*", process="caddy", pid=2)]
        change = diff(before, after)
        self.assertFalse(change.any)
        self.assertEqual(change.unchanged, 1)


class BaselineTests(unittest.TestCase):
    def test_save_and_load_roundtrip(self):
        listeners = [
            Listener(port=22, address="*", proto="tcp", process="sshd", pid=122),
            Listener(port=8000, address="127.0.0.1", proto="tcp", process="python3", pid=5120),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "ports.json")
            baseline.save(listeners, path)
            loaded = baseline.load(path)

        self.assertEqual(loaded, listeners)

    def test_saved_file_is_valid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "ports.json")
            baseline.save([Listener(port=22)], path)
            with open(path, encoding="utf-8") as handle:
                payload = json.load(handle)

        self.assertEqual(payload["version"], baseline.FORMAT_VERSION)
        self.assertIn("saved_at", payload)
        self.assertEqual(payload["listeners"][0]["port"], 22)

    def test_rejects_unknown_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "ports.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"version": 999, "listeners": []}, handle)
            with self.assertRaises(ValueError):
                baseline.load(path)


if __name__ == "__main__":
    unittest.main()

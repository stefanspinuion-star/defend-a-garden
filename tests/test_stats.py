"""The live plaque's data: parse the Roblox games API answer; never break on a failure."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import fetch_stats  # noqa: E402


class StatsTest(unittest.TestCase):
    sample = json.loads((ROOT / "tests" / "data" / "games.json").read_text("utf-8"))

    def test_parse(self):
        now = datetime(2026, 12, 19, 10, 30, tzinfo=timezone.utc)
        got = fetch_stats.parse(self.sample, now)
        self.assertEqual(set(got), {"playing", "visits", "at"})
        self.assertIsInstance(got["playing"], int)
        self.assertEqual(got["at"], "2026-12-19T10:30:00Z")

    def test_failure_keeps_old_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "stats.json"
            out.write_text('{"old": true}', encoding="utf-8")
            with mock.patch.object(fetch_stats, "fetch", side_effect=OSError("offline")):
                self.assertEqual(fetch_stats.main(str(out)), 0)
            self.assertEqual(out.read_text("utf-8"), '{"old": true}')

    def test_bad_shape_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "stats.json"
            with mock.patch.object(fetch_stats, "fetch", return_value={"data": []}):
                fetch_stats.main(str(out))
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()

"""Public API and CLI regressions for local Python park snapshots."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from core import Park


class SnapshotTests(unittest.TestCase):
    def make_park(self):
        park = Park(size=5, budget=120)
        park.add_path((1, 0))
        park.add_path((4, 4))  # disconnected path
        park.build((2, 0), 40, capacity=3, ticket=7, upkeep=4)
        park.build((0, 1), 20, capacity=2, ticket=3, upkeep=6)
        park.set_ride_open((0, 1), False)
        park.run_day(2)
        return park

    def test_corrupt_public_ride_cannot_create_negative_visitors_or_change_day(self):
        park = self.make_park()
        before = park.day, park.balance
        park.rides[(2, 0)].capacity = -1
        for operation in (lambda: park.preview_day(4),
                          lambda: park.run_day(4), park.render_map):
            with self.subTest(operation=operation), self.assertRaises(ValueError):
                operation()
            self.assertEqual((park.day, park.balance), before)

    def test_corrupt_layout_rejected_before_forecast_or_render(self):
        park = self.make_park()
        before = park.day, park.balance
        park.paths.add((99, 0))
        for operation in (lambda: park.run_day(4), park.render_map):
            with self.assertRaises(ValueError):
                operation()
        self.assertEqual((park.day, park.balance), before)

    def test_roundtrip_preserves_layout_day_economy_and_reset(self):
        park = self.make_park()
        with tempfile.TemporaryDirectory() as scratch:
            first = Path(scratch) / "first.json"
            second = Path(scratch) / "second.json"
            park.save_snapshot(first)
            restored = Park.load_snapshot(first)
            restored.save_snapshot(second)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(restored.render_map(), park.render_map())
            self.assertEqual(restored.preview_day(8), park.preview_day(8))
            self.assertEqual(restored.run_day(8), park.run_day(8))
            restored.reset()
            self.assertEqual((restored.balance, restored.day), (120, 0))
            self.assertEqual(restored.paths, {(0, 0)})
            self.assertEqual(restored.rides, {})

    def test_maintenance_debt_can_be_roundtripped_without_forgiving_it(self):
        park = Park(budget=10)
        park.build((0, 1), 10, upkeep=3)
        park.run_day(0)
        self.assertEqual(park.balance, -3)
        with tempfile.TemporaryDirectory() as scratch:
            file = Path(scratch) / "debt.json"
            park.save_snapshot(file)
            restored = Park.load_snapshot(file)
            self.assertEqual(restored.balance, -3)
            self.assertEqual(restored.run_day(0)["balance"], -6)

    def test_existing_snapshot_is_never_overwritten(self):
        park = self.make_park()
        with tempfile.TemporaryDirectory() as scratch:
            file = Path(scratch) / "park.json"
            park.save_snapshot(file)
            original = file.read_bytes()
            park.run_day(9)
            with self.assertRaises(FileExistsError):
                park.save_snapshot(file)
            self.assertEqual(file.read_bytes(), original)
            self.assertEqual(list(Path(scratch).iterdir()), [file])
            if os.name == "posix":
                self.assertEqual(file.stat().st_mode & 0o077, 0)

    def test_failed_final_link_cleans_temporary_and_preserves_state(self):
        park = self.make_park()
        before = park.preview_day(2)
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "not-saved.json"
            with patch("core.os.link", side_effect=OSError("simulated I/O failure")):
                with self.assertRaises(OSError):
                    park.save_snapshot(path)
            self.assertEqual(list(Path(scratch).iterdir()), [])
            self.assertEqual(park.preview_day(2), before)

    def test_malformed_snapshots_are_rejected_and_preserved(self):
        park = self.make_park()
        with tempfile.TemporaryDirectory() as scratch:
            clean = Path(scratch) / "clean.json"
            park.save_snapshot(clean)
            data = json.loads(clean.read_bytes())
            malformed = [
                {**data, "version": 2}, {**data, "day": True},
                {**data, "paths": [[0, 0], [0, 0]]}, {**data, "paths": [[1, 0]]},
                {**data, "paths": [[0, 0], [2, 0]]},
                {**data, "paths": [[0, 0], [9, 0]]},
                {**data, "rides": [*data["rides"], data["rides"][0]]},
                {**data, "rides": [{**data["rides"][0], "capacity": -1}]},
                {**data, "rides": [{**data["rides"][0], "opened": 1}]},
                {**data, "extra": "unrecognized"},
            ]
            inputs = [json.dumps(item).encode() for item in malformed]
            inputs += [b'{"version":1,"version":1}', b'\xff', b'[' + b' ' * 1_000_000 + b']']
            for index, contents in enumerate(inputs):
                with self.subTest(index=index):
                    file = Path(scratch) / f"bad-{index}.json"
                    file.write_bytes(contents)
                    with self.assertRaises(ValueError):
                        Park.load_snapshot(file)
                    self.assertEqual(file.read_bytes(), contents)

    @unittest.skipUnless(os.name == "posix", "POSIX file type and link checks")
    def test_symlink_and_fifo_are_not_read_or_overwritten(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            known = root / "known.json"
            known.write_bytes(b'unchanged')
            link = root / "link.json"
            link.symlink_to(known)
            fifo = root / "pipe.json"
            os.mkfifo(fifo)
            for path in (link, fifo):
                with self.subTest(path=path.name):
                    with self.assertRaises((ValueError, OSError)):
                        Park.load_snapshot(path)
                    with self.assertRaises(FileExistsError):
                        self.make_park().save_snapshot(path)
            self.assertEqual(known.read_bytes(), b'unchanged')

    def test_cli_load_day_save_and_refuse_overwrite(self):
        script = Path(__file__).resolve().parents[1] / "core.py"
        with tempfile.TemporaryDirectory() as scratch:
            first = Path(scratch) / "first.json"
            second = Path(scratch) / "second.json"
            base = [sys.executable, str(script)]
            subprocess.run(base + ["--save", str(first)], check=True, capture_output=True, timeout=5)
            original = first.read_bytes()
            subprocess.run(base + ["--load", str(first), "--visitors", "0",
                                   "--save", str(second)], check=True, capture_output=True, timeout=5)
            self.assertEqual(json.loads(second.read_bytes())["day"], 2)
            self.assertEqual(first.read_bytes(), original)
            output = subprocess.check_output(base + ["--load", str(first), "--map"], text=True, timeout=5)
            self.assertEqual(output.splitlines(), ["E+A....."] + ["........"] * 7)
            failed = subprocess.run(base + ["--load", str(first), "--save", str(first)],
                                    capture_output=True, timeout=5)
            self.assertNotEqual(failed.returncode, 0)
            self.assertNotIn(b"Traceback", failed.stderr)
            self.assertEqual(first.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()

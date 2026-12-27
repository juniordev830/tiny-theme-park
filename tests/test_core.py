import json
import subprocess
import tempfile
import sys
import unittest
from pathlib import Path
from core import Park


class ParkTests(unittest.TestCase):
    def test_budget_and_visitor_capacity(self):
        park = Park(budget=150)
        park.add_path((1, 0))
        park.build((2, 0), cost=100, capacity=5, ticket=10, upkeep=3)
        self.assertEqual(park.balance, 50)
        report = park.run_day(20)
        self.assertEqual(report["served"], 5)
        self.assertEqual(report["revenue"], 50)
        self.assertEqual(report["maintenance"], 3)
        self.assertEqual(report["balance"], 97)

    def test_same_layout_serves_in_map_order_regardless_of_build_order(self):
        attractions = [((2, 0), 11), ((0, 1), 13), ((3, 1), 17)]
        parks = []
        for order in (attractions, reversed(attractions)):
            park = Park(budget=100)
            for cell in ((1, 0), (1, 1), (2, 1)):
                park.add_path(cell)
            for cell, ticket in order:
                park.build(cell, cost=10, capacity=2, ticket=ticket, upkeep=2)
            parks.append(park)
        self.assertEqual(parks[0].render_map(), parks[1].render_map())
        expected = {"day": 1, "served": 3, "revenue": 35,
                    "maintenance": 6, "balance": 99}
        for park in parks:
            with self.subTest(build_order=list(park.rides)):
                self.assertEqual(park.preview_day(3), expected)
                self.assertEqual((park.day, park.balance), (0, 70))
                self.assertEqual(park.run_day(3), expected)
                self.assertEqual((park.day, park.balance), (1, 99))

    def test_disconnected_paths_do_not_serve(self):
        park = Park()
        park.add_path((5, 5))
        park.build((5, 6), 20)
        self.assertEqual(park.run_day(20)["served"], 0)

    def test_no_negative_budget_on_build(self):
        park = Park(budget=10)
        with self.assertRaises(ValueError):
            park.build((1, 1), 11)
        self.assertEqual(park.balance, 10)
        self.assertFalse(park.rides)

    def test_reset_and_repeatability(self):
        park = Park()
        park.add_path((1, 0))
        park.build((2, 0), 20)
        first = park.run_day(8)
        park.reset()
        park.add_path((1, 0))
        park.build((2, 0), 20)
        self.assertEqual(park.run_day(8), first)
        with self.assertRaises(ValueError):
            park.run_day(-1)


    def test_preview_matches_next_day_without_changing_park(self):
        park = Park(budget=150)
        park.add_path((1, 0))
        park.build((2, 0), 100, capacity=3, ticket=5, upkeep=2)
        park.build((1, 1), 10, upkeep=4)
        park.rides[(1, 1)].opened = False
        before = (park.day, park.balance, set(park.paths), set(park.rides))
        expected = {"day": 1, "served": 3, "revenue": 15, "maintenance": 6, "balance": 49}
        self.assertEqual(park.preview_day(7), expected)
        self.assertEqual(park.preview_day(7), expected)
        self.assertEqual((park.day, park.balance, park.paths, set(park.rides)), before)
        self.assertFalse(park.rides[(1, 1)].opened)
        self.assertEqual(park.run_day(7), expected)
        self.assertEqual((park.day, park.balance), (1, 49))

    def test_closing_ride_keeps_maintenance_and_reopening_restores_access(self):
        park = Park(budget=100)
        park.add_path((1, 0))
        park.build((2, 0), cost=40, capacity=3, ticket=7, upkeep=4)
        park.set_ride_open((2, 0), False)
        park.set_ride_open((2, 0), False)
        self.assertEqual((park.balance, park.day), (60, 0))
        closed = {"day": 1, "served": 0, "revenue": 0, "maintenance": 4, "balance": 56}
        self.assertEqual(park.preview_day(10), closed)
        self.assertEqual(park.run_day(10), closed)

        park.set_ride_open((2, 0), True)
        self.assertEqual((park.balance, park.day), (56, 1))
        opened = {"day": 2, "served": 3, "revenue": 21, "maintenance": 4, "balance": 73}
        self.assertEqual(park.preview_day(10), opened)
        self.assertEqual(park.run_day(10), opened)

    def test_changing_ride_status_rejects_invalid_cells_and_non_boolean_values(self):
        park = Park()
        park.add_path((1, 0))
        park.build((2, 0), 20)
        before = park.preview_day(7)
        for position, state in (((2, 0), 0), ((2, 0), "false"), ((1, 0), False),
                                ((3, 3), False), ((-1, 0), False), ([2, 0], False)):
            with self.subTest(position=position, state=state), self.assertRaises(ValueError):
                park.set_ride_open(position, state)
        self.assertEqual(park.preview_day(7), before)
        self.assertEqual((park.balance, park.day), (480, 0))

    def test_preview_uses_current_layout_and_honors_zero_visitors(self):
        park = Park()
        park.build((2, 0), 20, upkeep=3)
        self.assertEqual(park.preview_day(5)["served"], 0)
        park.add_path((1, 0))
        self.assertEqual(park.preview_day(5)["served"], 5)
        self.assertEqual(park.preview_day(0),
                         {"day": 1, "served": 0, "revenue": 0, "maintenance": 3, "balance": 477})
        for operation in (park.preview_day, park.run_day):
            with self.assertRaises(ValueError):
                operation(-1)
        self.assertEqual((park.day, park.balance), (0, 480))


    def test_preview_period_matches_repeated_days_without_mutation(self):
        park = Park(budget=30)
        park.add_path((1, 0))
        park.build((2, 0), 20, capacity=3, ticket=7, upkeep=4)
        park.build((4, 4), 10, upkeep=6)
        park.run_day(0)
        before = (park.day, park.balance, park.render_map())
        forecast = park.preview_period(2, 4)
        self.assertEqual((park.day, park.balance, park.render_map()), before)
        actual = [park.run_day(2) for _ in range(4)]
        self.assertEqual(forecast, {"days": 4, "first_day": 2, "last_day": 5,
            "served": sum(row["served"] for row in actual),
            "revenue": sum(row["revenue"] for row in actual),
            "maintenance": sum(row["maintenance"] for row in actual),
            "balance": park.balance})

    def test_preview_period_rejects_invalid_horizon_and_supports_debt(self):
        park = Park(budget=0)
        park.build((1, 0), 0, upkeep=5)
        for days in (0, -1, 366, True, 1.5):
            with self.assertRaises(ValueError):
                park.preview_period(0, days)
        with self.assertRaises(ValueError):
            park.preview_period(-1, 3)
        self.assertEqual(park.preview_period(0, 365)["balance"], -1825)
        self.assertEqual((park.day, park.balance), (0, 0))

    def test_variable_forecast_matches_individual_days_and_preserves_layout(self):
        park = Park(budget=100)
        park.add_path((1, 0))
        park.build((2, 0), 50, capacity=3, ticket=7, upkeep=4)
        park.build((4, 4), 20, upkeep=3)
        park.run_day(0)
        before = (park.day, park.balance, park.render_map())
        counts = [0, 2, 8]
        forecast = park.preview_sequence(counts)
        self.assertEqual((park.day, park.balance, park.render_map()), before)
        actual = [park.run_day(count) for count in counts]
        self.assertEqual(forecast["daily"], [
            {**report, "visitors": count, "unserved": count - report["served"]}
            for count, report in zip(counts, actual)
        ])
        self.assertEqual(forecast["summary"], {
            "days": 3, "first_day": 2, "last_day": 4, "served": 5,
            "revenue": 35, "maintenance": 21, "balance": park.balance,
            "visitors": 10, "unserved": 5,
        })

    def test_variable_forecast_rejects_invalid_counts_and_horizon(self):
        park = Park()
        before = (park.day, park.balance, park.render_map())
        for values in ([], [0] * 366, [1, -1], [True], [1.0], "1,2", None):
            with self.subTest(values=values), self.assertRaises(ValueError):
                park.preview_sequence(values)
        self.assertEqual(park.preview_sequence([0] * 365)["summary"]["days"], 365)
        self.assertEqual((park.day, park.balance, park.render_map()), before)

    def test_cli_variable_forecast_is_read_only(self):
        script = Path(__file__).resolve().parents[1] / "core.py"
        with tempfile.TemporaryDirectory() as scratch:
            source = Path(scratch) / "before.json"
            target = Path(scratch) / "after.json"
            park = Park()
            park.build((1, 0), 50, capacity=2)
            park.save_snapshot(source)
            original = source.read_bytes()
            base = [sys.executable, str(script), "--load", str(source)]
            result = subprocess.run(base + ["--forecast-sequence", "0, 1,8"],
                                    check=True, capture_output=True, timeout=5)
            self.assertEqual(json.loads(result.stdout), park.preview_sequence([0, 1, 8]))
            for options in (["--forecast-sequence", "0,,1"],
                            ["--forecast-sequence", "-1,2"],
                            ["--forecast-sequence", "1,2", "--visitors", "1"],
                            ["--forecast-sequence", "1,2", "--save", str(target)]):
                refused = subprocess.run(base + options, capture_output=True, timeout=5)
                self.assertEqual((refused.returncode, refused.stdout), (2, b""))
                self.assertNotIn(b"Traceback", refused.stderr)
            self.assertFalse(target.exists())
            self.assertEqual(source.read_bytes(), original)

    def test_cli_period_preview_preserves_snapshot(self):
        script = Path(__file__).resolve().parents[1] / "core.py"
        with tempfile.TemporaryDirectory() as scratch:
            source = Path(scratch) / "source.json"
            target = Path(scratch) / "target.json"
            Park().save_snapshot(source)
            original = source.read_bytes()
            base = [sys.executable, str(script), "--load", str(source)]
            result = subprocess.run(base + ["--forecast", "3", "--visitors", "0"],
                                    check=True, capture_output=True, timeout=5)
            self.assertEqual(json.loads(result.stdout), {"days": 3, "first_day": 1,
                "last_day": 3, "served": 0, "revenue": 0, "maintenance": 0,
                "balance": 500})
            for options in (["--forecast", "0"], ["--forecast", "366"],
                            ["--forecast", "2", "--map"],
                            ["--forecast", "2", "--save", str(target)]):
                result = subprocess.run(base + options, capture_output=True, timeout=5)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
            self.assertFalse(target.exists())
            self.assertEqual(source.read_bytes(), original)

    def test_advance_period_matches_forecast_and_is_atomic_on_invalid_input(self):
        park = Park(budget=30)
        park.add_path((1, 0))
        park.build((2, 0), 20, capacity=2, ticket=7, upkeep=4)
        park.run_day(0)
        before = (park.day, park.balance, park.render_map())
        for visitors, days in ((-1, 3), (1, 0), (1, 366), (True, 1)):
            with self.assertRaises(ValueError):
                park.advance_period(visitors, days)
            self.assertEqual((park.day, park.balance, park.render_map()), before)
        forecast = park.preview_period(2, 365)
        self.assertEqual(park.advance_period(2, 365), forecast)
        self.assertEqual((park.day, park.balance), (forecast["last_day"], forecast["balance"]))
        self.assertEqual(park.render_map(), before[2])

    def test_cli_advance_period_saves_new_snapshot_only(self):
        script = Path(__file__).resolve().parents[1] / "core.py"
        with tempfile.TemporaryDirectory() as scratch:
            source = Path(scratch) / "before.json"
            target = Path(scratch) / "after.json"
            park = Park(budget=0)
            park.build((1, 0), 0, upkeep=3)
            park.save_snapshot(source)
            original = source.read_bytes()
            command = [sys.executable, str(script), "--load", str(source),
                       "--advance", "3", "--visitors", "0", "--save", str(target)]
            result = subprocess.run(command, check=True, capture_output=True, timeout=5)
            expected = park.preview_period(0, 3)
            self.assertEqual(json.loads(result.stdout), expected)
            restored = Park.load_snapshot(target)
            self.assertEqual((restored.day, restored.balance), (3, -9))
            self.assertEqual(restored.render_map(), park.render_map())
            saved = target.read_bytes()
            for invalid in (command, command + ["--forecast", "3"],
                            command[:4] + ["--advance", "0", "--save", str(target)]):
                refused = subprocess.run(invalid, capture_output=True, timeout=5)
                self.assertEqual((refused.returncode, refused.stdout), (2, b""))
            self.assertEqual(target.read_bytes(), saved)
            self.assertEqual(source.read_bytes(), original)

    def test_ride_diagnostics_explain_allocation_and_unserved_visitors(self):
        park = Park(size=6, budget=100)
        park.add_path((1, 0))
        park.build((5, 5), 10, capacity=9, upkeep=4)
        park.build((1, 1), 10, capacity=3, ticket=7, upkeep=2)
        park.build((2, 0), 10, capacity=2, ticket=5, upkeep=1)
        park.build((0, 1), 10, capacity=9, upkeep=3)
        park.set_ride_open((0, 1), False)
        before = (park.day, park.balance, park.render_map())
        result = park.preview_diagnostics(6)
        self.assertEqual(result["summary"], park.preview_day(6))
        self.assertEqual(result["unserved"], 1)
        self.assertEqual(result["rides"], [
            {"position": [2, 0], "status": "available", "capacity": 2,
             "served": 2, "revenue": 10, "maintenance": 1, "net": 9},
            {"position": [0, 1], "status": "closed", "capacity": 9,
             "served": 0, "revenue": 0, "maintenance": 3, "net": -3},
            {"position": [1, 1], "status": "available", "capacity": 3,
             "served": 3, "revenue": 21, "maintenance": 2, "net": 19},
            {"position": [5, 5], "status": "disconnected", "capacity": 9,
             "served": 0, "revenue": 0, "maintenance": 4, "net": -4},
        ])
        limited = park.preview_diagnostics(1)
        self.assertEqual([ride["served"] for ride in limited["rides"]], [1, 0, 0, 0])
        self.assertEqual(limited["unserved"], 0)
        self.assertEqual(limited["rides"][2]["status"], "available")
        self.assertEqual(Park().preview_diagnostics(5), {
            "summary": Park().preview_day(5), "unserved": 5, "rides": []})
        self.assertEqual((park.day, park.balance, park.render_map()), before)
        park.set_ride_open((5, 5), False)
        self.assertEqual(park.preview_diagnostics(1)["rides"][-1]["status"], "closed")
        with self.assertRaises(ValueError):
            park.preview_diagnostics(-1)

    def test_cli_ride_diagnostics_preserves_snapshot_and_rejects_save(self):
        script = Path(__file__).resolve().parents[1] / "core.py"
        with tempfile.TemporaryDirectory() as scratch:
            source = Path(scratch) / "source.json"
            target = Path(scratch) / "target.json"
            park = Park()
            park.build((2, 0), 10)
            park.save_snapshot(source)
            original = source.read_bytes()
            command = [sys.executable, str(script), "--load", str(source),
                       "--diagnostics", "--visitors", "4"]
            result = subprocess.run(command, check=True, capture_output=True, timeout=5)
            self.assertEqual(json.loads(result.stdout), park.preview_diagnostics(4))
            for options in (["--save", str(target)], ["--map"], ["--forecast", "2"]):
                refused = subprocess.run(command + options, capture_output=True, timeout=5)
                self.assertEqual(refused.returncode, 2)
                self.assertEqual(refused.stdout, b"")
            self.assertFalse(target.exists())
            self.assertEqual(source.read_bytes(), original)

    def test_remove_path_disconnects_then_readding_restores_access(self):
        park = Park()
        park.add_path((1, 0))
        park.add_path((2, 0))
        park.build((3, 0), cost=30, capacity=4, ticket=5, upkeep=3)
        self.assertEqual(park.preview_day(10)["served"], 4)
        park.remove_path((1, 0))
        self.assertEqual(park.connected_paths(), {(0, 0)})
        self.assertIn((2, 0), park.paths)
        self.assertIn((3, 0), park.rides)
        self.assertEqual((park.day, park.balance), (0, 470))
        closed = {"day": 1, "served": 0, "revenue": 0, "maintenance": 3, "balance": 467}
        self.assertEqual(park.preview_day(10), closed)
        self.assertEqual(park.run_day(10), closed)
        park.add_path((1, 0))
        opened = {"day": 2, "served": 4, "revenue": 20, "maintenance": 3, "balance": 484}
        self.assertEqual(park.preview_day(10), opened)
        self.assertEqual(park.run_day(10), opened)

    def test_remove_path_preserves_entrance_and_other_cells(self):
        park = Park()
        park.add_path((1, 0))
        park.build((2, 0), 20)
        before = (set(park.paths), dict(park.rides), park.day, park.balance)
        for cell in ((0, 0), (2, 0), (3, 0), (-1, 0), [1, 0]):
            with self.subTest(cell=cell), self.assertRaises(ValueError):
                park.remove_path(cell)
        self.assertEqual((park.paths, park.rides, park.day, park.balance), before)


class MapTests(unittest.TestCase):
    def test_map_distinguishes_paths_and_open_status_without_mutation(self):
        park = Park(size=5)
        park.add_path((1, 0))
        park.add_path((2, 0))
        park.build((3, 0), 10)
        park.build((0, 1), 10)
        park.set_ride_open((0, 1), False)
        self.assertEqual(park.render_map().splitlines(), ["E++A.", "F...."] + ["....."] * 3)
        park.remove_path((1, 0))
        before = park.preview_day(7)
        self.assertEqual(park.render_map().splitlines(), ["E.-A.", "F...."] + ["....."] * 3)
        self.assertEqual(park.preview_day(7), before)
        self.assertEqual((park.day, park.balance), (0, 480))

    def test_map_cli_shows_demo_without_advancing(self):
        script = Path(__file__).resolve().parents[1] / "core.py"
        result = subprocess.check_output([sys.executable, script, "--map"], text=True)
        self.assertEqual(result.splitlines(), ["E+A....."] + ["........"] * 7)


if __name__ == "__main__":
    unittest.main()

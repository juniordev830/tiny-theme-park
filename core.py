"""Grid-based theme park economics with deterministic visitor simulation."""
import argparse
import json
import os
from pathlib import Path
import stat
import tempfile
from collections import deque
from dataclasses import dataclass


MAX_SNAPSHOT_BYTES = 1_000_000


@dataclass
class Ride:
    position: tuple[int, int]
    capacity: int
    ticket: int
    upkeep: int
    opened: bool = True


def valid_ride_economics(capacity, ticket, upkeep):
    return (all(type(value) is int and value >= 0 for value in (capacity, ticket, upkeep))
            and capacity >= 1)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate snapshot key")
        result[key] = value
    return result


class Park:
    def __init__(self, size=8, budget=500):
        if type(size) is not int or not 3 <= size <= 50:
            raise ValueError("invalid park size")
        if type(budget) is not int or budget < 0:
            raise ValueError("invalid budget")
        self.initial_budget, self.size = budget, size
        self.reset()

    def reset(self):
        self.balance = self.initial_budget
        self.paths = {(0, 0)}
        self.rides = {}
        self.day = 0

    def inside(self, at):
        return (isinstance(at, tuple) and len(at) == 2 and
                all(type(x) is int and 0 <= x < self.size for x in at))

    def add_path(self, at):
        if not self.inside(at) or at in self.rides:
            raise ValueError("invalid or occupied cell")
        self.paths.add(at)

    def remove_path(self, at: tuple[int, int]) -> None:
        """Remove a path from the layout, keeping the park entrance intact."""
        if not self.inside(at) or at == (0, 0) or at not in self.paths:
            raise ValueError("no removable path at this cell")
        self.paths.remove(at)

    def build(self, at, cost, capacity=10, ticket=5, upkeep=2):
        if not self.inside(at) or at in self.paths or at in self.rides:
            raise ValueError("invalid attraction cell")
        if type(cost) is not int or cost < 0 or not valid_ride_economics(capacity, ticket, upkeep):
            raise ValueError("invalid attraction economics")
        if cost > self.balance:
            raise ValueError("insufficient funds")
        self.balance -= cost
        self.rides[at] = Ride(at, capacity, ticket, upkeep)

    def set_ride_open(self, at: tuple[int, int], opened: bool) -> None:
        """Change an existing ride's operating status without advancing the day."""
        if type(opened) is not bool:
            raise ValueError("ride status must be a boolean")
        if not self.inside(at) or at not in self.rides:
            raise ValueError("no attraction at this cell")
        self.rides[at].opened = opened

    def validate_state(self):
        """Reject corrupt public model data before deriving a report or snapshot."""
        if type(self.size) is not int or not 3 <= self.size <= 50:
            raise ValueError("invalid park size")
        if type(self.initial_budget) is not int or self.initial_budget < 0:
            raise ValueError("invalid initial budget")
        # Daily upkeep is allowed to produce debt. Preserve it rather than forgiving it.
        if type(self.balance) is not int or type(self.day) is not int or self.day < 0:
            raise ValueError("invalid park balance or day")
        if (not isinstance(self.paths, set) or (0, 0) not in self.paths
                or not all(self.inside(cell) for cell in self.paths)):
            raise ValueError("invalid park paths")
        if not isinstance(self.rides, dict):
            raise ValueError("invalid park rides")
        for cell, ride in self.rides.items():
            if (not self.inside(cell) or cell in self.paths or not isinstance(ride, Ride)
                    or not self.inside(ride.position) or ride.position != cell
                    or not valid_ride_economics(ride.capacity, ride.ticket, ride.upkeep)
                    or type(ride.opened) is not bool):
                raise ValueError("invalid attraction state")

    def connected_paths(self):
        self.validate_state()
        seen = {(0, 0)}
        queue = deque(seen)
        while queue:
            x, y = queue.popleft()
            for neighbor in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                if neighbor in self.paths and neighbor not in seen:
                    seen.add(neighbor)
                    queue.append(neighbor)
        return seen

    def render_map(self) -> str:
        """Show the current layout without changing the simulation."""
        connected = self.connected_paths()
        grid = [["."] * self.size for _ in range(self.size)]
        for x, y in self.paths:
            grid[y][x] = "+" if (x, y) in connected else "-"
        grid[0][0] = "E"
        for (x, y), ride in self.rides.items():
            grid[y][x] = "A" if ride.opened else "F"
        return "\n".join("".join(row) for row in grid)

    def preview_day(self, visitors: int) -> dict[str, int]:
        """Forecast the next day with the current layout without changing the park."""
        return self.preview_diagnostics(visitors)["summary"]

    def preview_diagnostics(self, visitors: int) -> dict:
        """Explain the next day's allocation and costs per attraction, read-only."""
        if type(visitors) is not int or visitors < 0:
            raise ValueError("invalid visitors")
        connected = self.connected_paths()
        revenue = expense = served = 0
        rides = []
        # Allocate scarce visitors in map order, not construction order.
        for (x, y), ride in sorted(self.rides.items(), key=lambda item: (item[0][1], item[0][0])):
            accessible = any(p in connected for p in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)))
            status = ("closed" if not ride.opened else
                      "available" if accessible else "disconnected")
            count = min(ride.capacity, visitors - served) if status == "available" else 0
            income = count * ride.ticket
            served += count
            revenue += income
            expense += ride.upkeep
            rides.append({"position": [x, y], "status": status, "capacity": ride.capacity,
                          "served": count, "revenue": income, "maintenance": ride.upkeep,
                          "net": income - ride.upkeep})
        return {"summary": {"day": self.day + 1, "served": served, "revenue": revenue,
                            "maintenance": expense, "balance": self.balance + revenue - expense},
                "unserved": visitors - served, "rides": rides}

    def preview_period(self, visitors: int, days: int) -> dict[str, int]:
        """Aggregate a fixed-layout scenario without advancing the simulation."""
        if type(days) is not int or not 1 <= days <= 365:
            raise ValueError("forecast days must be between 1 and 365")
        # Layout, visitor allocation and upkeep are identical on every day.
        # Funds only constrain construction, not daily operation.
        daily = self.preview_day(visitors)
        revenue = daily["revenue"] * days
        maintenance = daily["maintenance"] * days
        return {"days": days, "first_day": daily["day"], "last_day": self.day + days,
                "served": daily["served"] * days, "revenue": revenue,
                "maintenance": maintenance, "balance": self.balance + revenue - maintenance}

    def preview_sequence(self, visitors: list[int] | tuple[int, ...]) -> dict:
        """Forecast varying daily visitor counts, with no changes to the park."""
        if not isinstance(visitors, (list, tuple)) or not 1 <= len(visitors) <= 365:
            raise ValueError("forecast sequence must contain 1–365 days")
        if any(type(count) is not int or count < 0 for count in visitors):
            raise ValueError("invalid visitors")
        balance = self.balance
        daily = []
        summary = {"days": len(visitors), "first_day": self.day + 1,
                   "last_day": self.day + len(visitors), "served": 0,
                   "revenue": 0, "maintenance": 0, "visitors": 0,
                   "unserved": 0}
        for offset, count in enumerate(visitors, start=1):
            report = self.preview_day(count)
            balance += report["revenue"] - report["maintenance"]
            report.update(day=self.day + offset, balance=balance,
                          visitors=count, unserved=count - report["served"])
            daily.append(report)
            for key in ("served", "revenue", "maintenance", "visitors", "unserved"):
                summary[key] += report[key]
        summary["balance"] = balance
        return {"summary": summary, "daily": daily}

    def advance_period(self, visitors: int, days: int) -> dict[str, int]:
        """Advance a validated fixed-layout scenario by 1–365 days."""
        report = self.preview_period(visitors, days)
        self.balance = report["balance"]
        self.day = report["last_day"]
        return report

    def run_day(self, visitors: int) -> dict[str, int]:
        report = self.preview_day(visitors)
        self.balance = report["balance"]
        self.day = report["day"]
        return report

    def save_snapshot(self, destination):
        """Write a complete new local snapshot, never replacing an existing path."""
        self.validate_state()
        payload = {"version": 1, "size": self.size, "initial_budget": self.initial_budget,
                   "balance": self.balance, "day": self.day, "paths": sorted(self.paths),
                   "rides": [
                       {"position": cell, "capacity": ride.capacity, "ticket": ride.ticket,
                        "upkeep": ride.upkeep, "opened": ride.opened}
                       for cell, ride in sorted(self.rides.items())]}
        data = (json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
        if len(data) > MAX_SNAPSHOT_BYTES:
            raise ValueError("snapshot too large")
        destination = Path(destination)
        # A private temporary file is fully written before making the final link.
        # Hard-link creation is exclusive: no overwrite (including a symlink).
        output = tempfile.NamedTemporaryFile(dir=destination.parent, delete=False)
        temporary = Path(output.name)
        try:
            with output:
                output.write(data)
                output.flush()
                os.fsync(output.fileno())
            os.link(temporary, destination)
        finally:
            temporary.unlink()

    @classmethod
    def load_snapshot(cls, source):
        """Read only a bounded regular file; validate the entire candidate before returning."""
        source = Path(source)
        if source.is_symlink() or not source.is_file():
            raise ValueError("snapshot must be a regular file")
        flags = (os.O_RDONLY | getattr(os, "O_BINARY", 0)
                 | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
        with os.fdopen(os.open(source, flags), "rb") as incoming:
            info = os.fstat(incoming.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_SNAPSHOT_BYTES:
                raise ValueError("invalid snapshot file size or type")
            data = incoming.read(MAX_SNAPSHOT_BYTES + 1)
        if len(data) > MAX_SNAPSHOT_BYTES:
            raise ValueError("snapshot too large")
        try:
            payload = json.loads(data.decode("utf-8"), object_pairs_hook=unique_object)
        except (ValueError, RecursionError) as exc:
            raise ValueError("invalid snapshot JSON") from exc
        fields = {"version", "size", "initial_budget", "balance", "day", "paths", "rides"}
        if (not isinstance(payload, dict) or payload.keys() != fields
                or type(payload["version"]) is not int or payload["version"] != 1):
            raise ValueError("invalid snapshot version or fields")
        park = cls(payload["size"], payload["initial_budget"])
        park.balance, park.day = payload["balance"], payload["day"]
        if (not isinstance(payload["paths"], list) or not isinstance(payload["rides"], list)
                or len(payload["paths"]) + len(payload["rides"]) > park.size ** 2):
            raise ValueError("invalid snapshot layout")

        def position(value):
            if not isinstance(value, list) or not park.inside(tuple(value)):
                raise ValueError("invalid snapshot position")
            return tuple(value)

        park.paths = set()
        for value in payload["paths"]:
            cell = position(value)
            if cell in park.paths:
                raise ValueError("duplicate snapshot path")
            park.paths.add(cell)
        for item in payload["rides"]:
            if not isinstance(item, dict) or item.keys() != {"position", "capacity", "ticket", "upkeep", "opened"}:
                raise ValueError("invalid snapshot attraction fields")
            cell = position(item["position"])
            if cell in park.rides:
                raise ValueError("duplicate snapshot attraction")
            park.rides[cell] = Ride(cell, item["capacity"], item["ticket"], item["upkeep"], item["opened"])
        park.validate_state()
        return park


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the theme park demo.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--map", action="store_true", help="show the demo layout instead of running a day")
    mode.add_argument("--diagnostics", action="store_true", help="explain next-day results per attraction without advancing")
    mode.add_argument("--forecast", type=int, metavar="DAYS", help="preview totals for 1–365 days without advancing")
    mode.add_argument("--forecast-sequence", metavar="COUNTS", help="preview 1–365 comma-separated daily visitor counts without advancing")
    mode.add_argument("--advance", type=int, metavar="DAYS", help="simulate 1–365 days and optionally save the new state")
    parser.add_argument("--load", metavar="JSON", type=Path, help="load a local Python park snapshot")
    parser.add_argument("--save", metavar="JSON", type=Path, help="save the resulting state to a new file")
    parser.add_argument("--visitors", type=int, default=None, help="visitors for the simulated day (default 12)")
    args = parser.parse_args()
    if args.forecast_sequence is not None:
        if args.save is not None or args.visitors is not None:
            parser.error("--forecast-sequence cannot be combined with --save or --visitors")
        parts = args.forecast_sequence.split(",", 365)
        if not 1 <= len(parts) <= 365:
            parser.error("forecast sequence must contain 1–365 days")
        try:
            counts = [int(part.strip()) for part in parts]
        except ValueError:
            parser.error("invalid daily visitor count")
    if args.visitors is None:
        args.visitors = 12
    if args.forecast is not None and args.save is not None:
        parser.error("--forecast cannot be combined with --save")
    if args.diagnostics and args.save is not None:
        parser.error("--diagnostics cannot be combined with --save")
    try:
        if args.load:
            park = Park.load_snapshot(args.load)
        else:
            park = Park()
            park.add_path((1, 0))
            park.build((2, 0), 100)
        if args.forecast_sequence is not None:
            print(json.dumps(park.preview_sequence(counts), sort_keys=True))
        elif args.forecast is not None:
            print(json.dumps(park.preview_period(args.visitors, args.forecast), sort_keys=True))
        elif args.advance is not None:
            result = park.advance_period(args.visitors, args.advance)
            if args.save:
                park.save_snapshot(args.save)
            print(json.dumps(result, sort_keys=True))
        elif args.diagnostics:
            print(json.dumps(park.preview_diagnostics(args.visitors), sort_keys=True))
        else:
            result = park.render_map() if args.map else park.run_day(args.visitors)
            if args.save:
                park.save_snapshot(args.save)
            print(result)
    except ValueError as exc:
        parser.error(str(exc))
    except FileExistsError:
        parser.error("snapshot destination already exists")
    except OSError:
        parser.error("cannot read or create snapshot")

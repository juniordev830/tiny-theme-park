"""Grid-based theme park economics with deterministic visitor simulation."""
import argparse
from collections import deque
from dataclasses import dataclass


@dataclass
class Ride:
    position: tuple[int, int]
    capacity: int
    ticket: int
    upkeep: int
    opened: bool = True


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
        if any(type(x) is not int or x < 0 for x in (cost, capacity, ticket, upkeep)) or capacity < 1:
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

    def connected_paths(self):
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
        if type(visitors) is not int or visitors < 0:
            raise ValueError("invalid visitors")
        connected = self.connected_paths()
        revenue = expense = served = 0
        # Allocate scarce visitors in map order, not construction order.
        for (x, y), ride in sorted(self.rides.items(), key=lambda item: (item[0][1], item[0][0])):
            expense += ride.upkeep
            accessible = any(p in connected for p in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)))
            if ride.opened and accessible:
                count = min(ride.capacity, visitors - served)
                served += count
                revenue += count * ride.ticket
        return {"day": self.day + 1, "served": served, "revenue": revenue,
                "maintenance": expense, "balance": self.balance + revenue - expense}

    def run_day(self, visitors: int) -> dict[str, int]:
        report = self.preview_day(visitors)
        self.balance = report["balance"]
        self.day = report["day"]
        return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the theme park demo.")
    parser.add_argument("--map", action="store_true", help="show the demo layout instead of running a day")
    args = parser.parse_args()
    park = Park()
    park.add_path((1, 0))
    park.build((2, 0), 100)
    print(park.render_map() if args.map else park.run_day(12))

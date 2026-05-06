"""(c) Global Grid Stability.

Goal:
Check whether all city deficits can be satisfied through the existing undirected
transmission network while respecting line capacities.

Solution summary:
Connect surplus cities to a super-source and deficit cities to a super-sink,
run custom max-flow, and verify if total transferred power equals total deficit.
"""

from __future__ import annotations

import csv
import os
from collections import deque


def load_grid_data(csv_path: str) -> tuple[dict[str, dict[str, int]], dict[tuple[str, str], int]]:
    """Load city demand/generation and undirected line capacities from CSV."""
    city_power: dict[str, dict[str, int]] = {}
    undirected_edges: dict[tuple[str, str], int] = {}

    with open(csv_path, "r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file, skipinitialspace=True)
        if reader.fieldnames is None:
            raise ValueError("CSV file is missing a header row.")

        reader.fieldnames = [name.strip().lstrip("\ufeff") for name in reader.fieldnames]

        for row in reader:
            city_from = row["city_from"].strip()
            city_to = row["city_to"].strip()

            demand_from = int(round(float(row["demand_from_MW"])))
            generation_from = int(round(float(row["generation_from_MW"])))
            demand_to = int(round(float(row["demand_to_MW"])))
            generation_to = int(round(float(row["generation_to_MW"])))
            capacity_mw = int(round(float(row["capacity_MW"])))

            for city, demand, generation in (
                (city_from, demand_from, generation_from),
                (city_to, demand_to, generation_to),
            ):
                if city not in city_power:
                    city_power[city] = {"demand": demand, "generation": generation}
                    continue

                existing = city_power[city]
                if existing["demand"] != demand or existing["generation"] != generation:
                    raise ValueError(
                        f"Inconsistent demand/generation for {city}. "
                        f"Existing=({existing['demand']}, {existing['generation']}), "
                        f"New=({demand}, {generation})"
                    )

            edge_key = tuple(sorted((city_from, city_to)))
            undirected_edges[edge_key] = undirected_edges.get(edge_key, 0) + capacity_mw

    return city_power, undirected_edges


def add_directed_edge(
    residual: dict[str, dict[str, int]],
    u: str,
    v: str,
    capacity: int,
) -> None:
    """Add or accumulate directed capacity and ensure reverse arc exists."""
    if capacity < 0:
        raise ValueError("Edge capacity cannot be negative.")

    residual.setdefault(u, {})
    residual.setdefault(v, {})
    residual[u][v] = residual[u].get(v, 0) + capacity
    residual[v].setdefault(u, 0)


def bfs_augmenting_path(
    residual: dict[str, dict[str, int]],
    source: str,
    sink: str,
) -> tuple[int, dict[str, str | None]]:
    """Find one augmenting path in the residual graph using BFS."""
    parent: dict[str, str | None] = {source: None}
    path_capacity: dict[str, int] = {source: 10**18}
    queue: deque[str] = deque([source])

    while queue:
        u = queue.popleft()
        for v, cap in residual[u].items():
            if cap <= 0 or v in parent:
                continue

            parent[v] = u
            path_capacity[v] = min(path_capacity[u], cap)

            if v == sink:
                return path_capacity[v], parent

            queue.append(v)

    return 0, parent


def edmonds_karp(
    residual: dict[str, dict[str, int]],
    source: str,
    sink: str,
) -> int:
    """Compute max flow with a custom Edmonds-Karp implementation."""
    max_flow = 0

    while True:
        bottleneck, parent = bfs_augmenting_path(residual, source, sink)
        if bottleneck == 0:
            break

        max_flow += bottleneck
        v = sink
        while parent[v] is not None:
            u = parent[v]
            residual[u][v] -= bottleneck
            residual[v][u] = residual[v].get(u, 0) + bottleneck
            v = u

    return max_flow


def evaluate_global_stability(csv_path: str) -> dict[str, object]:
    """Build super-source/super-sink model and test if all deficits are satisfiable."""
    city_power, undirected_edges = load_grid_data(csv_path)

    net = {
        city: values["generation"] - values["demand"]
        for city, values in city_power.items()
    }
    surpluses = {city: value for city, value in net.items() if value > 0}
    deficits = {city: -value for city, value in net.items() if value < 0}

    total_surplus = sum(surpluses.values())
    total_deficit = sum(deficits.values())

    super_source = "__SUPER_SOURCE__"
    super_sink = "__SUPER_SINK__"
    residual: dict[str, dict[str, int]] = {}

    # Undirected lines are modeled as two directed arcs with equal capacity.
    for (u, v), cap in undirected_edges.items():
        add_directed_edge(residual, u, v, cap)
        add_directed_edge(residual, v, u, cap)

    for city, surplus in surpluses.items():
        add_directed_edge(residual, super_source, city, surplus)

    for city, deficit in deficits.items():
        add_directed_edge(residual, city, super_sink, deficit)

    initial_super_edges = {city: residual[super_source].get(city, 0) for city in surpluses}

    max_transferred = edmonds_karp(residual, super_source, super_sink)

    used_supply = {
        city: initial_super_edges[city] - residual[super_source].get(city, 0)
        for city in surpluses
    }
    used_supply = {city: amount for city, amount in used_supply.items() if amount > 0}

    unmet_deficit = max(0, total_deficit - max_transferred)
    stable = max_transferred == total_deficit

    return {
        "stable": stable,
        "total_surplus": total_surplus,
        "total_deficit": total_deficit,
        "max_transferred": max_transferred,
        "unmet_deficit": unmet_deficit,
        "used_supply": used_supply,
        "surplus_count": len(surpluses),
        "deficit_count": len(deficits),
    }


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "data", "ny_power_grid_data.csv")

    result = evaluate_global_stability(csv_path)

    print("(c) Global Grid Stability")
    print("-" * 40)
    print(f"Total surplus in grid: {result['total_surplus']} MW")
    print(f"Total deficit in grid: {result['total_deficit']} MW")
    print(f"Max transferable to deficit cities: {result['max_transferred']} MW")
    print(f"Surplus cities: {result['surplus_count']}")
    print(f"Deficit cities: {result['deficit_count']}")

    print("\nCities actively supplying power:")
    for city, amount in sorted(result["used_supply"].items(), key=lambda item: (-item[1], item[0])):
        print(f"  {city}: {amount} MW")

    print("\nStability verdict:")
    if result["stable"]:
        print("  YES - the current infrastructure can satisfy all deficits (no blackouts).")
    else:
        print("  NO - the network cannot satisfy all deficits.")
        print(f"  Unmet deficit: {result['unmet_deficit']} MW")

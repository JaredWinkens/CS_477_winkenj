"""(b-4) Absolute Maximum Power to NYC.

Goal:
Ignore generation/demand values and find, for every city, the maximum flow that
can be pushed to New York using undirected line capacities.

Solution summary:
For each city as source, run a custom Edmonds-Karp max-flow computation to
New York and keep the city that yields the highest achievable MW flow.
"""

from __future__ import annotations

import csv
import os
from collections import deque


def build_undirected_capacity_graph(csv_path: str) -> tuple[list[str], dict[tuple[str, str], int]]:
    """Build an undirected capacity map keyed by sorted city pairs."""
    nodes: set[str] = set()
    edge_capacity: dict[tuple[str, str], int] = {}

    with open(csv_path, "r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file, skipinitialspace=True)
        if reader.fieldnames is None:
            raise ValueError("CSV file is missing a header row.")

        reader.fieldnames = [name.strip().lstrip("\ufeff") for name in reader.fieldnames]

        for row in reader:
            city_from = row["city_from"].strip()
            city_to = row["city_to"].strip()
            capacity_mw = int(round(float(row["capacity_MW"])))

            nodes.add(city_from)
            nodes.add(city_to)

            edge = tuple(sorted((city_from, city_to)))
            edge_capacity[edge] = edge_capacity.get(edge, 0) + capacity_mw

    return sorted(nodes), edge_capacity


def build_residual_graph(
    nodes: list[str],
    undirected_edges: dict[tuple[str, str], int],
) -> dict[str, dict[str, int]]:
    """Initialize a residual graph for an undirected-capacity network.

    Each undirected edge is represented with symmetric residual capacities.
    """
    residual: dict[str, dict[str, int]] = {node: {} for node in nodes}

    for (u, v), cap in undirected_edges.items():
        residual[u][v] = residual[u].get(v, 0) + cap
        residual[v][u] = residual[v].get(u, 0) + cap

    return residual


def bfs_augmenting_path(
    residual: dict[str, dict[str, int]],
    source: str,
    sink: str,
) -> tuple[int, dict[str, str | None]]:
    """Find one augmenting path with BFS and return bottleneck capacity."""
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


def edmonds_karp_max_flow(
    nodes: list[str],
    undirected_edges: dict[tuple[str, str], int],
    source: str,
    sink: str,
) -> int:
    """Compute max flow from source to sink using a custom Edmonds-Karp."""
    residual = build_residual_graph(nodes, undirected_edges)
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


def max_flow_to_nyc_by_source(
    nodes: list[str],
    undirected_edges: dict[tuple[str, str], int],
    sink: str = "New York",
) -> dict[str, int]:
    """Compute max flow to NYC from every other city with custom solver."""
    if sink not in nodes:
        raise ValueError(f"Sink city '{sink}' is not present in the graph.")

    flows: dict[str, int] = {}
    for source in nodes:
        if source == sink:
            continue

        flows[source] = edmonds_karp_max_flow(nodes, undirected_edges, source, sink)

    return flows


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "data", "ny_power_grid_data.csv")

    nodes, edges = build_undirected_capacity_graph(csv_path)
    flow_results = max_flow_to_nyc_by_source(nodes, edges, sink="New York")

    if not flow_results:
        raise RuntimeError("No source cities found to evaluate.")

    best_city, best_flow = max(flow_results.items(), key=lambda item: item[1])

    print("(b-4) Absolute Maximum Power to NYC")
    print("-" * 45)
    print("Max flow from each city to New York (MW):")
    for city, flow in sorted(flow_results.items(), key=lambda item: (-item[1], item[0])):
        print(f"  {city}: {flow} MW")

    print("\nBest source city:")
    print(f"  {best_city} with maximum flow {best_flow} MW to New York")

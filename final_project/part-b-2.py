"""(b-2) Powering NYC & Yonkers: shortest-distance supply routing.

Goal:
Route the required power to New York and Yonkers while minimizing total
distance-weighted transmission (MW * km), using shortest graph paths.

Solution summary:
Treat supplier-to-target routes by shortest-path distance, then solve a
minimum-cost transport allocation to decide which cities send each MW amount.
"""

from __future__ import annotations

import csv
import os

import networkx as nx


def build_grid_graph(csv_path: str) -> nx.Graph:
    """Build an undirected city graph with node demand/generation attributes."""
    graph = nx.Graph()

    with open(csv_path, "r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file, skipinitialspace=True)
        if reader.fieldnames is None:
            raise ValueError("CSV file is missing a header row.")

        reader.fieldnames = [name.strip().lstrip("\ufeff") for name in reader.fieldnames]

        for row in reader:
            city_from = row["city_from"].strip()
            city_to = row["city_to"].strip()

            demand_from = int(float(row["demand_from_MW"]))
            generation_from = int(float(row["generation_from_MW"]))
            demand_to = int(float(row["demand_to_MW"]))
            generation_to = int(float(row["generation_to_MW"]))
            distance_km = float(row["distance_km"])

            if city_from in graph.nodes:
                node = graph.nodes[city_from]
                if node["demand_MW"] != demand_from or node["generation_MW"] != generation_from:
                    raise ValueError(f"Inconsistent demand/generation values for {city_from}.")
            else:
                graph.add_node(city_from, demand_MW=demand_from, generation_MW=generation_from)

            if city_to in graph.nodes:
                node = graph.nodes[city_to]
                if node["demand_MW"] != demand_to or node["generation_MW"] != generation_to:
                    raise ValueError(f"Inconsistent demand/generation values for {city_to}.")
            else:
                graph.add_node(city_to, demand_MW=demand_to, generation_MW=generation_to)

            graph.add_edge(city_from, city_to, distance_km=distance_km, weight=distance_km)

    return graph


def city_net_power(graph: nx.Graph) -> dict[str, int]:
    """Compute net power (generation - demand) per city."""
    return {
        city: int(data["generation_MW"] - data["demand_MW"])
        for city, data in graph.nodes(data=True)
    }


def solve_shortest_distance_supply(
    graph: nx.Graph, targets: list[str]
) -> tuple[list[dict[str, object]], dict[str, int], dict[str, int]]:
    """Solve a min-cost transport problem from surplus cities to target deficits.

    Cost on each supplier-target lane is the shortest-path distance in km.
    """
    net = city_net_power(graph)

    deficits = {city: -net[city] for city in targets if net.get(city, 0) < 0}
    suppliers = {
        city: surplus
        for city, surplus in net.items()
        if city not in targets and surplus > 0
    }

    total_deficit = sum(deficits.values())
    total_supply = sum(suppliers.values())
    if total_supply < total_deficit:
        raise ValueError(
            f"Insufficient supply: have {total_supply} MW, need {total_deficit} MW."
        )

    # Precompute shortest routes and distances for each supplier->target option.
    shortest_dist: dict[tuple[str, str], float] = {}
    shortest_path: dict[tuple[str, str], list[str]] = {}
    for supplier in suppliers:
        for target in deficits:
            dist = nx.shortest_path_length(graph, supplier, target, weight="distance_km")
            path = nx.shortest_path(graph, supplier, target, weight="distance_km")
            shortest_dist[(supplier, target)] = float(dist)
            shortest_path[(supplier, target)] = path

    transport = nx.DiGraph()

    for supplier, surplus in suppliers.items():
        transport.add_node(supplier, demand=-surplus)

    for target, deficit in deficits.items():
        transport.add_node(target, demand=deficit)

    # If total supply exceeds demand, allow unused supply to flow to a dummy sink.
    overflow = total_supply - total_deficit
    dummy_sink = "__UNUSED_SURPLUS__"
    if overflow > 0:
        transport.add_node(dummy_sink, demand=overflow)

    for supplier, surplus in suppliers.items():
        for target in deficits:
            # Integer weight keeps min_cost_flow robust while preserving ordering.
            weight = int(round(shortest_dist[(supplier, target)] * 1000))
            transport.add_edge(
                supplier,
                target,
                capacity=surplus,
                weight=weight,
            )

        if overflow > 0:
            transport.add_edge(supplier, dummy_sink, capacity=surplus, weight=0)

    flow_dict = nx.min_cost_flow(transport)

    allocations: list[dict[str, object]] = []
    for supplier in suppliers:
        for target in deficits:
            amount = int(flow_dict[supplier].get(target, 0))
            if amount <= 0:
                continue

            allocations.append(
                {
                    "supplier": supplier,
                    "target": target,
                    "amount_MW": amount,
                    "distance_km": shortest_dist[(supplier, target)],
                    "path": shortest_path[(supplier, target)],
                }
            )

    allocations.sort(key=lambda x: (x["distance_km"], -int(x["amount_MW"]), x["supplier"]))
    return allocations, deficits, suppliers


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "data", "ny_power_grid_data.csv")

    grid = build_grid_graph(csv_path)
    targets = ["New York", "Yonkers"]

    allocations, deficits, suppliers = solve_shortest_distance_supply(grid, targets)

    total_delivered = sum(int(item["amount_MW"]) for item in allocations)
    total_required = sum(deficits.values())
    total_distance_work = sum(int(item["amount_MW"]) * float(item["distance_km"]) for item in allocations)

    print("(b-2) Powering NYC & Yonkers: Shortest Distance Supply")
    print("-" * 60)
    print("Deficits:")
    for city, deficit in deficits.items():
        print(f"  {city}: {deficit} MW")

    print("\nChosen supply routes (sorted by shortest distance):")
    for item in allocations:
        path_str = " -> ".join(item["path"])
        print(
            f"  {item['supplier']} -> {item['target']}: "
            f"{item['amount_MW']} MW, "
            f"distance {item['distance_km']:.1f} km, "
            f"path: {path_str}"
        )

    print("\nSummary:")
    print(f"  Total delivered: {total_delivered} MW")
    print(f"  Total required: {total_required} MW")
    print(f"  Total distance work (MW*km): {total_distance_work:.1f}")
    print(f"  Supplier cities available: {len(suppliers)}")

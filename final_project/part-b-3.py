"""(b-3) Powering NYC & Yonkers: cheapest supply using min-cost max-flow.

Objective:
Satisfy the total NYC + Yonkers deficit while minimizing transmission cost,
where edge cost is flow_MW * distance_km and each line respects capacity_MW.

Solution summary:
Build a capacity-constrained flow network and run min-cost max-flow so power
is routed to meet NYC/Yonkers demand at minimum total MW*km cost.
"""

from __future__ import annotations

import csv
import os

import networkx as nx


def build_grid_graph(csv_path: str) -> nx.Graph:
	"""Build an undirected city graph with demand/generation and line metadata."""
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

			distance_km = int(round(float(row["distance_km"])))
			capacity_mw = int(round(float(row["capacity_MW"])))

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

			graph.add_edge(
				city_from,
				city_to,
				distance_km=distance_km,
				capacity_MW=capacity_mw,
			)

	return graph


def city_net_power(graph: nx.Graph) -> dict[str, int]:
	"""Compute city net power as generation - demand."""
	return {
		city: int(data["generation_MW"] - data["demand_MW"])
		for city, data in graph.nodes(data=True)
	}


def solve_min_cost_supply(
	graph: nx.Graph, targets: list[str]
) -> tuple[int, dict[str, int], dict[str, int], dict[str, dict[str, int]]]:
	"""Run min-cost max-flow to satisfy target deficits with line capacities."""
	net = city_net_power(graph)

	deficits = {city: -net[city] for city in targets if net.get(city, 0) < 0}
	suppliers = {
		city: surplus
		for city, surplus in net.items()
		if city not in targets and surplus > 0
	}

	total_required = sum(deficits.values())
	total_supply = sum(suppliers.values())
	if total_required == 0:
		return 0, {}, deficits, {}
	if total_supply < total_required:
		raise ValueError(
			f"Insufficient supplier surplus: have {total_supply} MW, need {total_required} MW."
		)

	super_source = "__SOURCE__"
	super_sink = "__SINK__"

	flow_network = nx.DiGraph()

	for supplier, surplus in suppliers.items():
		flow_network.add_edge(super_source, supplier, capacity=surplus, weight=0)

	for target, deficit in deficits.items():
		flow_network.add_edge(target, super_sink, capacity=deficit, weight=0)

	# Represent each undirected line as two directed arcs with equal cost/capacity.
	for u, v, data in graph.edges(data=True):
		cap = int(data["capacity_MW"])
		dist = int(data["distance_km"])
		flow_network.add_edge(u, v, capacity=cap, weight=dist)
		flow_network.add_edge(v, u, capacity=cap, weight=dist)

	flow = nx.max_flow_min_cost(
		flow_network,
		super_source,
		super_sink,
		capacity="capacity",
		weight="weight",
	)

	total_sent = int(sum(flow[super_source].values()))
	if total_sent < total_required:
		raise ValueError(
			"Network line capacities cannot deliver enough power to NYC and Yonkers. "
			f"Delivered {total_sent} MW out of {total_required} MW required."
		)

	total_cost = int(nx.cost_of_flow(flow_network, flow, weight="weight"))
	supplier_contributions = {
		supplier: int(flow[super_source].get(supplier, 0))
		for supplier in suppliers
		if int(flow[super_source].get(supplier, 0)) > 0
	}

	target_deliveries = {
		target: int(flow[target].get(super_sink, 0))
		for target in deficits
	}

	return total_cost, supplier_contributions, target_deliveries, deficits


if __name__ == "__main__":
	base_dir = os.path.dirname(os.path.abspath(__file__))
	csv_path = os.path.join(base_dir, "data", "ny_power_grid_data.csv")

	grid = build_grid_graph(csv_path)
	targets = ["New York", "Yonkers"]

	total_cost, supplier_contributions, target_deliveries, deficits = solve_min_cost_supply(
		grid,
		targets,
	)

	print("(b-3) Powering NYC & Yonkers: Cheapest Supply (Distance x Amount)")
	print("-" * 70)
	print("Target deficits:")
	for city, deficit in deficits.items():
		delivered = target_deliveries.get(city, 0)
		print(f"  {city}: need {deficit} MW, delivered {delivered} MW")

	print("\nSupplier contributions:")
	for city, amount in sorted(supplier_contributions.items(), key=lambda item: (-item[1], item[0])):
		print(f"  {city}: {amount} MW")

	print("\nTotal cost (sum of MW * km across line flows):")
	print(f"  {total_cost} MW*km")

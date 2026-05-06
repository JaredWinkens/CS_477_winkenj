'''
(a) GPS: Shortest Driving Path

The Goal: Find the shortest driving distance from your starting point (Utica) to five specific destinations: Jamestown, NYC, Elmira, Rochester, and Niagara Falls.

How to interpret the data: Treat the network as an undirected graph (because cars can drive both ways between cities). Use distance_km as the weight of the edges.

The Algorithm: You should use Dijkstra’s Algorithm to find the shortest path from a single source (Utica) to those specific target nodes.
'''

import networkx as nx
import matplotlib.pyplot as plt
from collections import deque
import heapq
import csv
import os


def build_undirected_graph_from_csv(csv_path):
    """Read a CSV file and convert it into an undirected graph.

    Expected columns:
    city_from, city_to, demand_from_MW, generation_from_MW,
    demand_to_MW, generation_to_MW, distance_km, capacity_MW
    """
    graph = nx.Graph()
    required_columns = [
        "city_from",
        "city_to",
        "demand_from_MW",
        "generation_from_MW",
        "demand_to_MW",
        "generation_to_MW",
        "distance_km",
        "capacity_MW",
    ]

    with open(csv_path, "r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file, skipinitialspace=True)
        if reader.fieldnames is None:
            raise ValueError("CSV file is missing a header row.")

        # Normalize headers to tolerate whitespace and UTF-8 BOM.
        reader.fieldnames = [name.strip().lstrip("\ufeff") for name in reader.fieldnames]

        missing_columns = [col for col in required_columns if col not in reader.fieldnames]
        if missing_columns:
            raise ValueError(
                f"Missing required columns: {', '.join(missing_columns)}. "
                f"Found columns: {', '.join(reader.fieldnames)}"
            )

        for row in reader:
            city_from = row["city_from"].strip()
            city_to = row["city_to"].strip()

            demand_from = float(row["demand_from_MW"])
            generation_from = float(row["generation_from_MW"])
            demand_to = float(row["demand_to_MW"])
            generation_to = float(row["generation_to_MW"])
            distance_km = float(row["distance_km"])
            capacity_mw = float(row["capacity_MW"])

            graph.add_node(
                city_from,
                demand_MW=demand_from,
                generation_MW=generation_from,
            )
            graph.add_node(
                city_to,
                demand_MW=demand_to,
                generation_MW=generation_to,
            )

            graph.add_edge(
                city_from,
                city_to,
                distance_km=distance_km,
                capacity_MW=capacity_mw,
                weight=distance_km,
            )

    return graph

def dijkstra(graph, start, target):
    """Implement Dijkstra's algorithm to find the shortest path from start to target."""
    # Priority queue to store (distance, node)
    queue = [(0, start)]
    # Dictionary to store the shortest distance to each node
    distances = {node: float('inf') for node in graph.nodes}
    distances[start] = 0
    # Dictionary to store the previous node in the optimal path
    prev_nodes = {node: None for node in graph.nodes}

    while queue:
        current_distance, current_node = heapq.heappop(queue)

        # If we reached the target, we can reconstruct the path
        if current_node == target:
            path = []
            while current_node is not None:
                path.append(current_node)
                current_node = prev_nodes[current_node]
            return path[::-1], distances[target]

        # If the distance is greater than the recorded distance, skip
        if current_distance > distances[current_node]:
            continue

        for neighbor in graph.neighbors(current_node):
            edge_weight = graph[current_node][neighbor]['weight']
            distance = current_distance + edge_weight

            if distance < distances[neighbor]:
                distances[neighbor] = distance
                prev_nodes[neighbor] = current_node
                heapq.heappush(queue, (distance, neighbor))

    return None, float('inf')  # Return None if no path is found

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "data", "ny_power_grid_data.csv")
    
    graph = build_undirected_graph_from_csv(csv_path)

    start_city = "Utica"
    target_cities = ["Jamestown", "New York", "Elmira", "Rochester", "Niagara Falls"]

    for target_city in target_cities:
        path, distance = dijkstra(graph, start_city, target_city)
        if path is not None:
            print(f"Shortest path from {start_city} to {target_city}: {' -> '.join(path)} (Distance: {distance} km)")
        else:
            print(f"No path found from {start_city} to {target_city}.")



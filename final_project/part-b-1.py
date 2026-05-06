"""(b-1) Powering NYC & Yonkers: Feasibility check.

Goal:
Determine whether the rest of the grid can theoretically cover shortages
in New York City and Yonkers using only city-level supply and demand totals.

Solution summary:
Compute each city's net power (generation minus demand), sum NYC+Yonkers
deficits, and compare that total against all non-deficit city surpluses.
"""

from __future__ import annotations

import csv
import os


def load_city_power_status(csv_path: str) -> dict[str, dict[str, float]]:
    """Load demand/generation per city from edge-list style CSV data.

    The file includes each city in many rows as city_from and city_to.
    We store each city's demand and generation once and validate consistency.
    """
    city_power: dict[str, dict[str, float]] = {}

    with open(csv_path, "r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file, skipinitialspace=True)
        if reader.fieldnames is None:
            raise ValueError("CSV file is missing a header row.")

        reader.fieldnames = [name.strip().lstrip("\ufeff") for name in reader.fieldnames]

        for row in reader:
            city_pairs = [
                (
                    row["city_from"].strip(),
                    float(row["demand_from_MW"]),
                    float(row["generation_from_MW"]),
                ),
                (
                    row["city_to"].strip(),
                    float(row["demand_to_MW"]),
                    float(row["generation_to_MW"]),
                ),
            ]

            for city, demand, generation in city_pairs:
                if city not in city_power:
                    city_power[city] = {"demand": demand, "generation": generation}
                    continue

                existing = city_power[city]
                if existing["demand"] != demand or existing["generation"] != generation:
                    raise ValueError(
                        f"Inconsistent demand/generation found for {city}. "
                        f"Existing=({existing['demand']}, {existing['generation']}), "
                        f"New=({demand}, {generation})"
                    )

    return city_power


def compute_city_net_power(city_power: dict[str, dict[str, float]]) -> dict[str, float]:
    """Return net power (generation - demand) per city."""
    return {
        city: values["generation"] - values["demand"]
        for city, values in city_power.items()
    }


def feasibility_for_nyc_and_yonkers(city_net_power: dict[str, float]) -> dict[str, float | bool]:
    """Compare NYC+Yonkers total deficit to total surplus from supplier cities."""
    target_cities = {"New York", "Yonkers"}

    total_target_deficit = sum(
        -city_net_power[city]
        for city in target_cities
        if city in city_net_power and city_net_power[city] < 0
    )

    total_supplier_surplus = sum(
        net_power
        for city, net_power in city_net_power.items()
        if city not in target_cities and net_power > 0
    )

    return {
        "total_target_deficit_mw": total_target_deficit,
        "total_supplier_surplus_mw": total_supplier_surplus,
        "is_feasible": total_supplier_surplus >= total_target_deficit,
        "margin_mw": total_supplier_surplus - total_target_deficit,
    }


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "data", "ny_power_grid_data.csv")

    city_power = load_city_power_status(csv_path)
    city_net_power = compute_city_net_power(city_power)
    result = feasibility_for_nyc_and_yonkers(city_net_power)

    print("(b-1) Powering NYC & Yonkers: Feasibility Check")
    print("-" * 52)
    print(f"New York net power: {city_net_power['New York']:.0f} MW")
    print(f"Yonkers net power: {city_net_power['Yonkers']:.0f} MW")
    print(f"Total NYC + Yonkers deficit: {result['total_target_deficit_mw']:.0f} MW")
    print(f"Total surplus from self-sufficient cities: {result['total_supplier_surplus_mw']:.0f} MW")

    if result["is_feasible"]:
        print(f"Feasible: YES (surplus exceeds deficit by {result['margin_mw']:.0f} MW)")
    else:
        print(f"Feasible: NO (short by {-result['margin_mw']:.0f} MW)")



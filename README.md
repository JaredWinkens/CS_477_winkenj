# NY Power Grid Analysis (CS 477 Final Project)

This project analyzes a New York power grid dataset using graph algorithms and flow optimization.

## Project Goals

- Part A: Find shortest driving paths from Utica to key destination cities.
- Part B-1: Check whether total statewide surplus can cover NYC + Yonkers deficits.
- Part B-2: Route supply to NYC + Yonkers by shortest-distance supplier paths.
- Part B-3: Minimize total transmission cost (MW * km) with line capacity constraints.
- Part B-4: Compute absolute maximum transferable power to NYC from each city.
- Part C: Evaluate full-grid stability with a super-source/super-sink max-flow model.

## Project Structure

- final_project/part-a.py
- final_project/part-b-1.py
- final_project/part-b-2.py
- final_project/part-b-3.py
- final_project/part-b-4.py
- final_project/part-c.py
- final_project/main.py
- final_project/data/ny_power_grid_data.csv
- requirements.txt

## Environment Setup

1. Create/activate your Python environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

If you use the class conda environment:

```bash
conda activate CS477
```

## Run Individual Parts

From the repository root:

```bash
python final_project/part-a.py
python final_project/part-b-1.py
python final_project/part-b-2.py
python final_project/part-b-3.py
python final_project/part-b-4.py
python final_project/part-c.py
```

## Run Everything + Export Report

Use the main runner to execute all parts and export a formatted report:

```bash
python final_project/main.py
```

This generates:

- final_project/reports/latest_report.txt
- final_project/reports/power_grid_report_YYYYMMDD_HHMMSS.txt

## Notes

- The dataset is treated as an undirected network for most power-flow analyses.
- Part B-4 and Part C use custom Edmonds-Karp style max-flow implementations.
- Main output is both terminal summary and report files for submission-ready results.

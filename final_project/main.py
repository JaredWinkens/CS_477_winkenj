"""Run project parts (A through C), print results, and export a formatted report."""

from __future__ import annotations

import datetime as dt
import os
import subprocess
import sys
from dataclasses import dataclass


@dataclass
class ScriptResult:
	"""Execution result for a single part script."""

	label: str
	filename: str
	return_code: int
	stdout: str
	stderr: str

	@property
	def status(self) -> str:
		return "SUCCESS" if self.return_code == 0 else "FAILED"


def run_script(base_dir: str, label: str, filename: str) -> ScriptResult:
	"""Execute one Python script and capture output."""
	script_path = os.path.join(base_dir, filename)

	if not os.path.exists(script_path):
		return ScriptResult(
			label=label,
			filename=filename,
			return_code=1,
			stdout="",
			stderr=f"Script not found: {script_path}",
		)

	completed = subprocess.run(
		[sys.executable, script_path],
		cwd=base_dir,
		capture_output=True,
		text=True,
		check=False,
	)

	return ScriptResult(
		label=label,
		filename=filename,
		return_code=completed.returncode,
		stdout=completed.stdout.strip(),
		stderr=completed.stderr.strip(),
	)


def format_console_output(results: list[ScriptResult], report_path: str) -> str:
	"""Create a concise console summary."""
	lines: list[str] = []
	lines.append("NY Power Grid Project Runner")
	lines.append("=" * 60)

	for result in results:
		lines.append(f"{result.label} ({result.filename}): {result.status}")

	lines.append("-" * 60)
	success_count = sum(1 for result in results if result.return_code == 0)
	lines.append(f"Completed {success_count}/{len(results)} scripts successfully.")
	lines.append(f"Report written to: {report_path}")
	return "\n".join(lines)


def format_report(results: list[ScriptResult]) -> str:
	"""Create a detailed plain-text report."""
	generated_at = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

	lines: list[str] = []
	lines.append("NY Power Grid Project Report")
	lines.append("=" * 80)
	lines.append(f"Generated at: {generated_at}")
	lines.append("")

	lines.append("Execution Summary")
	lines.append("-" * 80)
	for result in results:
		lines.append(
			f"{result.label:<10} | {result.filename:<14} | "
			f"{result.status:<7} | return code {result.return_code}"
		)

	lines.append("")
	lines.append("Detailed Outputs")
	lines.append("-" * 80)

	for result in results:
		lines.append("")
		lines.append(f"[{result.label}] {result.filename}")
		lines.append(f"Status: {result.status}")
		lines.append("~" * 80)

		if result.stdout:
			lines.append("STDOUT:")
			lines.append(result.stdout)
		else:
			lines.append("STDOUT: <empty>")

		if result.stderr:
			lines.append("")
			lines.append("STDERR:")
			lines.append(result.stderr)

		lines.append("~" * 80)

	return "\n".join(lines) + "\n"


def write_report(base_dir: str, report_content: str) -> str:
	"""Write report to final_project/reports and return file path."""
	report_dir = os.path.join(base_dir, "reports")
	os.makedirs(report_dir, exist_ok=True)

	timestamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
	report_filename = f"power_grid_report_{timestamp}.txt"
	report_path = os.path.join(report_dir, report_filename)

	with open(report_path, "w", encoding="utf-8") as report_file:
		report_file.write(report_content)

	latest_report_path = os.path.join(report_dir, "latest_report.txt")
	with open(latest_report_path, "w", encoding="utf-8") as latest_file:
		latest_file.write(report_content)

	return report_path


def main() -> None:
	base_dir = os.path.dirname(os.path.abspath(__file__))

	scripts_to_run = [
		("Part A", "part-a.py"),
		("Part B-1", "part-b-1.py"),
		("Part B-2", "part-b-2.py"),
		("Part B-3", "part-b-3.py"),
		("Part B-4", "part-b-4.py"),
		("Part C", "part-c.py"),
	]

	results = [run_script(base_dir, label, filename) for label, filename in scripts_to_run]

	report_content = format_report(results)
	report_path = write_report(base_dir, report_content)

	console_output = format_console_output(results, report_path)
	print(console_output)


if __name__ == "__main__":
	main()

import argparse
import subprocess
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
PYTHON = ROOT_DIR / "venv" / "bin" / "python"


def run(command):
    print(f"\n>>> {' '.join(str(part) for part in command)}")
    subprocess.run(command, cwd=ROOT_DIR, check=True)


def main():
    parser = argparse.ArgumentParser(description="Run full diploma experiment pipeline.")
    parser.add_argument("--iterations", type=int, default=50)
    parser.add_argument("--warmup", type=int, default=10)
    parser.add_argument("--scaling-iterations", type=int, default=10)
    parser.add_argument("--scaling-profiles", nargs="+", default=["small", "medium"])
    parser.add_argument("--skip-scenarios", action="store_true")
    args = parser.parse_args()

    audit_log = ROOT_DIR / "artifacts" / "audit_log.csv"
    if audit_log.exists():
        audit_log.unlink()

    run([str(PYTHON), "init_complex_data.py"])
    run([str(PYTHON), "scripts/export_policy_matrix.py"])
    run([str(PYTHON), "scripts/export_scenario_matrix.py"])
    run([str(PYTHON), "-m", "pytest", "-q"])
    if not args.skip_scenarios:
        run([str(PYTHON), "scripts/run_scenarios.py", "--reset-each"])
    run([str(PYTHON), "scripts/benchmark.py", "--reset", "--iterations", str(args.iterations), "--warmup", str(args.warmup)])
    run([
        str(PYTHON),
        "scripts/scaling_benchmark.py",
        "--profiles",
        *args.scaling_profiles,
        "--iterations",
        str(args.scaling_iterations),
    ])
    run([str(PYTHON), "scripts/generate_charts.py"])
    run([str(PYTHON), "scripts/export_experiment_summary.py"])


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)

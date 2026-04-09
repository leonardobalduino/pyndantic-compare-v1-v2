#!/usr/bin/env python3
"""
Compara o tempo de benchmark do Pydantic V1 vs V2
em função da quantidade de registros e gera um gráfico.
"""
import re
import subprocess
from pathlib import Path

import matplotlib.pyplot as plt

BASE = Path(__file__).parent

SIZES = [100, 500, 1_000, 5_000, 10_000, 50_000, 100_000]

PYTHON_V1 = BASE / "v1" / "venv" / "bin" / "python"
PYTHON_V2 = BASE / "v2" / "venv" / "bin" / "python"

TIME_PATTERN = re.compile(r"(\d+\.\d+)s$")


def run_benchmark(python: Path, script: Path, num_users: int) -> float:
    result = subprocess.run(
        [str(python), str(script), "--num-users", str(num_users)],
        capture_output=True,
        text=True,
    )
    for line in result.stdout.splitlines():
        match = TIME_PATTERN.search(line)
        if match:
            return float(match.group(1))
    raise RuntimeError(
        f"Não foi possível extrair o tempo de '{script}' com {num_users} registros.\n"
        f"stdout: {result.stdout}\nstderr: {result.stderr}"
    )


def main():
    times_v1: list[float] = []
    times_v2: list[float] = []

    print(f"{'Registros':>10}  {'V1 (s)':>10}  {'V2 (s)':>10}  {'Speedup':>10}")
    print("-" * 48)

    for n in SIZES:
        t1 = run_benchmark(PYTHON_V1, BASE / "v1" / "user.py", n)
        t2 = run_benchmark(PYTHON_V2, BASE / "v2" / "user.py", n)
        speedup = t1 / t2 if t2 > 0 else float("inf")
        times_v1.append(t1)
        times_v2.append(t2)
        print(f"{n:>10}  {t1:>10.4f}  {t2:>10.4f}  {speedup:>9.1f}x")

    # --- Gráfico ---
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle("Pydantic V1 vs V2 — Tempo de validação", fontsize=14, fontweight="bold")

    # Tempo absoluto
    ax1 = axes[0]
    ax1.plot(SIZES, times_v1, marker="o", label="V1 (Python)", color="#e07b54")
    ax1.plot(SIZES, times_v2, marker="s", label="V2 (Rust Core)", color="#4c8cbf")
    ax1.set_xlabel("Número de registros")
    ax1.set_ylabel("Tempo (s)")
    ax1.set_title("Tempo absoluto")
    ax1.legend()
    ax1.grid(True, linestyle="--", alpha=0.5)
    ax1.set_xscale("log")

    # Speedup
    speedups = [v1 / v2 for v1, v2 in zip(times_v1, times_v2)]
    ax2 = axes[1]
    ax2.bar([str(n) for n in SIZES], speedups, color="#4c8cbf", edgecolor="white")
    ax2.axhline(y=1, color="gray", linestyle="--", linewidth=0.8)
    ax2.set_xlabel("Número de registros")
    ax2.set_ylabel("Speedup (V1 / V2)")
    ax2.set_title("Quanto V2 é mais rápido que V1")
    for i, v in enumerate(speedups):
        ax2.text(i, v + 0.05, f"{v:.1f}x", ha="center", va="bottom", fontsize=9)
    ax2.grid(axis="y", linestyle="--", alpha=0.5)

    plt.tight_layout()
    output = BASE / "benchmark_result.png"
    plt.savefig(output, dpi=150)
    print(f"\nGráfico salvo em: {output}")

    plt.show()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Benchmark comparativo do endpoint GET /users entre Pydantic V1 e V2.

O endpoint GET /users?count=N valida N usuários no servidor e retorna
o tempo de validação pydantic (total_time) no corpo da resposta, além
do tempo de round-trip HTTP medido pelo cliente.

O modo --range-mode executa o benchmark para cada valor de COUNT_SIZES
e plota um gráfico comparativo com matplotlib.

Pré-requisito: as APIs devem estar em execução:
  v1 (porta 8000): make -C v1 run  ou  docker compose up
  v2 (porta 8001): make -C v2 run  ou  docker compose up

Uso:
  python benchmark_api.py
  python benchmark_api.py --range-mode
  python benchmark_api.py --range-mode --num-requests 5 --concurrency 3
"""
import argparse
import asyncio
import time
from pathlib import Path

import httpx
import matplotlib.pyplot as plt

URL_V1 = "http://localhost:8000"
URL_V2 = "http://localhost:8001"

# Range de contagens usadas no modo --range-mode
COUNT_SIZES = [1, 100, 1_000, 10_000, 100_000, 500_000]


class BenchmarkApiTester:
    """
    Executa requisições GET /users?count=N contra uma API e coleta métricas
    de tempo HTTP (round-trip) e tempo de validação pydantic (total_time).
    """

    def __init__(
        self,
        base_url: str,
        count: int = 1000,
        print_logs: bool = False,
    ) -> None:
        """
        Parameters:
            base_url: URL base da API (ex: http://localhost:8000).
            count: Número de usuários a validar por requisição (?count=N).
            print_logs: Se True, exibe log de cada requisição.
        """
        self.endpoint = f"{base_url}/users"
        self.count = count
        self.print_logs = print_logs

    async def _send_request(self, request_id: int) -> dict:
        """
        Envia uma requisição GET /users?count=N e retorna as métricas.

        Parameters:
            request_id: Identificador sequencial da requisição.

        Returns:
            Dicionário com: id, status_code, elapsed (HTTP round-trip),
            pydantic_time (tempo de validação no servidor), success e error.
        """
        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=300.0) as client:
                response = await client.get(
                    self.endpoint,
                    params={"count": self.count},
                )
            elapsed = time.perf_counter() - start
            success = response.status_code == 200

            # total_time retornado pelo servidor (validação pydantic pura)
            pydantic_time: float | None = None
            if success:
                body = response.json()
                pydantic_time = body.get("total_time")

            if self.print_logs:
                status = "✅" if success else "❌"
                py_str = f" | pydantic: {pydantic_time:.4f}s" if pydantic_time else ""
                print(
                    f"  [{request_id}] {status} HTTP {response.status_code}"
                    f" — {elapsed:.4f}s{py_str}"
                )

            return {
                "id": request_id,
                "status_code": response.status_code,
                "elapsed": elapsed,
                "pydantic_time": pydantic_time,
                "success": success,
            }

        except Exception as exc:
            elapsed = time.perf_counter() - start
            if self.print_logs:
                print(f"  [{request_id}] ❌ ERRO — {elapsed:.4f}s | {exc}")
            return {
                "id": request_id,
                "status_code": 0,
                "elapsed": elapsed,
                "pydantic_time": None,
                "success": False,
                "error": str(exc),
            }

    async def run(
        self,
        num_requests: int = 10,
        concurrency: int = 1,
    ) -> tuple[list[dict], float]:
        """
        Executa num_requests requisições com o nível de concorrência indicado.

        Parameters:
            num_requests: Quantidade de requisições a enviar.
            concurrency: Número máximo de requisições simultâneas.
                         1 = sequencial.

        Returns:
            Tupla (lista de resultados, tempo total de execução em segundos).
        """
        mode = "SEQUENCIAL" if concurrency == 1 else f"CONCORRENTE (x{concurrency})"
        print(f"  🚀 {num_requests} requisições {mode} → {self.endpoint}?count={self.count}")

        semaphore = asyncio.Semaphore(concurrency)

        async def bounded(req_id: int) -> dict:
            async with semaphore:
                return await self._send_request(req_id)

        start = time.perf_counter()
        tasks = [bounded(i) for i in range(1, num_requests + 1)]
        results = list(await asyncio.gather(*tasks))
        total_time = time.perf_counter() - start

        return results, total_time


def print_stats(label: str, results: list[dict], total_time: float) -> None:
    """
    Exibe estatísticas de uma rodada de benchmark.

    Parameters:
        label: Identificador da versão (ex: "V1", "V2").
        results: Lista de resultados retornada por BenchmarkApiTester.run().
        total_time: Tempo total de execução da rodada.
    """
    total = len(results)
    ok = sum(1 for r in results if r["success"])
    failed = total - ok

    print(f"\n{'=' * 40}")
    print(f"  📊 Pydantic {label}")
    print(f"{'=' * 40}")
    print(f"  Requisições : {total}  ✅ {ok}  ❌ {failed}")
    print(f"  Tempo total : {total_time:.4f}s")
    print(f"  Throughput  : {total / total_time:.2f} req/s")

    if ok:
        http_times = [r["elapsed"] for r in results if r["success"]]
        py_times = [r["pydantic_time"] for r in results if r["pydantic_time"] is not None]

        print(f"\n  ⏱  Round-trip HTTP (s):")
        print(f"     Média   : {sum(http_times) / len(http_times):.4f}")
        print(f"     Mínimo  : {min(http_times):.4f}")
        print(f"     Máximo  : {max(http_times):.4f}")

        if py_times:
            print(f"\n  🐍 Validação Pydantic no servidor (s):")
            print(f"     Média   : {sum(py_times) / len(py_times):.4f}")
            print(f"     Mínimo  : {min(py_times):.4f}")
            print(f"     Máximo  : {max(py_times):.4f}")

    if failed:
        error_counts: dict[str, int] = {}
        for r in results:
            if not r["success"]:
                key = r.get("error", f"HTTP {r['status_code']}")
                error_counts[key] = error_counts.get(key, 0) + 1
        print(f"\n  ❌ Erros:")
        for msg, qty in error_counts.items():
            print(f"     {msg}: {qty}x")


def print_comparison(
    results_v1: list[dict],
    results_v2: list[dict],
) -> None:
    """
    Imprime a comparação de speedup entre V1 e V2.

    Parameters:
        results_v1: Resultados do benchmark da API V1.
        results_v2: Resultados do benchmark da API V2.
    """
    py_v1 = [r["pydantic_time"] for r in results_v1 if r["pydantic_time"] is not None]
    py_v2 = [r["pydantic_time"] for r in results_v2 if r["pydantic_time"] is not None]

    if not py_v1 or not py_v2:
        return

    avg_v1 = sum(py_v1) / len(py_v1)
    avg_v2 = sum(py_v2) / len(py_v2)
    speedup = avg_v1 / avg_v2 if avg_v2 > 0 else float("inf")

    print(f"\n{'=' * 40}")
    print("  🏆 Comparativo (validação pydantic)")
    print(f"{'=' * 40}")
    print(f"  V1 média : {avg_v1:.4f}s")
    print(f"  V2 média : {avg_v2:.4f}s")
    print(f"  Speedup  : {speedup:.1f}x  {'(V2 mais rápido)' if speedup >= 1 else '(V1 mais rápido)'}")


def avg_pydantic_time(results: list[dict]) -> float | None:
    """
    Calcula a média do tempo de validação pydantic de uma lista de resultados.

    Parameters:
        results: Lista de resultados retornada por BenchmarkApiTester.run().

    Returns:
        Média em segundos ou None se nenhum resultado tiver pydantic_time.
    """
    times = [r["pydantic_time"] for r in results if r["pydantic_time"] is not None]
    return sum(times) / len(times) if times else None


async def run_range_benchmark(
    num_requests: int,
    concurrency: int,
    show_logs: bool,
) -> tuple[list[float | None], list[float | None]]:
    """
    Executa o benchmark para cada valor em COUNT_SIZES e coleta o tempo
    médio de validação pydantic de V1 e V2.

    Parameters:
        num_requests: Quantidade de requisições por contagem.
        concurrency: Nível de concorrência das requisições.
        show_logs: Se True, exibe log de cada requisição.

    Returns:
        Tupla (tempos_v1, tempos_v2) — uma lista por versão com a média
        de pydantic_time para cada entry de COUNT_SIZES.
    """
    times_v1: list[float | None] = []
    times_v2: list[float | None] = []

    header = f"{'Count':>8}  {'V1 (s)':>10}  {'V2 (s)':>10}  {'Speedup':>10}"
    print(f"\n{header}")
    print("-" * len(header))

    for count in COUNT_SIZES:
        t1 = BenchmarkApiTester(URL_V1, count=count, print_logs=show_logs)
        t2 = BenchmarkApiTester(URL_V2, count=count, print_logs=show_logs)

        results_v1, _ = await t1.run(num_requests, concurrency)
        results_v2, _ = await t2.run(num_requests, concurrency)

        avg_v1 = avg_pydantic_time(results_v1)
        avg_v2 = avg_pydantic_time(results_v2)

        times_v1.append(avg_v1)
        times_v2.append(avg_v2)

        if avg_v1 is not None and avg_v2 is not None:
            speedup = avg_v1 / avg_v2 if avg_v2 > 0 else float("inf")
            print(f"{count:>8}  {avg_v1:>10.4f}  {avg_v2:>10.4f}  {speedup:>9.1f}x")
        else:
            print(f"{count:>8}  {'ERRO':>10}  {'ERRO':>10}  {'—':>10}")

    return times_v1, times_v2


def plot_range_results(
    times_v1: list[float | None],
    times_v2: list[float | None],
    output: Path,
) -> None:
    """
    Gera e salva o gráfico comparativo de tempo médio de validação pydantic
    e speedup em função da quantidade de registros.

    Parameters:
        times_v1: Tempo médio de validação por count para a API V1.
        times_v2: Tempo médio de validação por count para a API V2.
        output: Caminho do arquivo PNG a salvar.
    """
    # Filtra pontos onde ambas as versões têm dados válidos
    valid = [
        (c, v1, v2)
        for c, v1, v2 in zip(COUNT_SIZES, times_v1, times_v2)
        if v1 is not None and v2 is not None
    ]
    if not valid:
        print("Nenhum dado válido para plotar.")
        return

    counts = [v[0] for v in valid]
    t_v1 = [v[1] for v in valid]
    t_v2 = [v[2] for v in valid]
    speedups = [v1 / v2 if v2 > 0 else 0.0 for v1, v2 in zip(t_v1, t_v2)]

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle(
        "Pydantic V1 vs V2 — Tempo de validação via API (GET /users)",
        fontsize=14,
        fontweight="bold",
    )

    # --- Painel 1: tempo absoluto ---
    ax1 = axes[0]
    ax1.plot(counts, t_v1, marker="o", label="V1", color="#e07b54")
    ax1.plot(counts, t_v2, marker="s", label="V2 (Rust Core)", color="#4c8cbf")
    ax1.set_xlabel("Número de registros (count)")
    ax1.set_ylabel("Tempo médio de validação (s)")
    ax1.set_title("Tempo absoluto")
    ax1.legend()
    ax1.grid(True, linestyle="--", alpha=0.5)
    ax1.set_xscale("log")

    # --- Painel 2: speedup V1 / V2 ---
    ax2 = axes[1]
    labels = [str(c) for c in counts]
    bars = ax2.bar(labels, speedups, color="#4c8cbf", edgecolor="white")
    ax2.axhline(y=1, color="gray", linestyle="--", linewidth=0.8)
    ax2.set_xlabel("Número de registros (count)")
    ax2.set_ylabel("Speedup (V1 / V2)")
    ax2.set_title("Quanto V2 é mais rápido que V1")
    for bar, v in zip(bars, speedups):
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            v + 0.02,
            f"{v:.1f}x",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    ax2.grid(axis="y", linestyle="--", alpha=0.5)

    plt.tight_layout()
    plt.savefig(output, dpi=150)
    print(f"\nGráfico salvo em: {output}")
    plt.show()


async def main() -> None:
    """Coordena os benchmarks de V1 e V2 e exibe a comparação final."""
    parser = argparse.ArgumentParser(
        description="Benchmark GET /users — Pydantic V1 vs V2"
    )
    parser.add_argument(
        "-n", "--num-requests", type=int, default=1,
        help="Número de requisições por API (padrão: 1)",
    )
    parser.add_argument(
        "--count", type=int, default=1000,
        help="Usuários validados por requisição, ?count=N (padrão: 1000)",
    )
    parser.add_argument(
        "-c", "--concurrency", type=int, default=1,
        help="Requisições simultâneas (padrão: 1 — sequencial)",
    )
    parser.add_argument(
        "-l", "--show-logs", action="store_true",
        help="Exibir log de cada requisição",
    )
    parser.add_argument(
        "--range-mode", action="store_true",
        help=f"Executa o benchmark para COUNT_SIZES={COUNT_SIZES} e plota o resultado",
    )
    args = parser.parse_args()
    
    print("\n📌 Benchmark range — Pydantic V1 vs V2")
    print(f"   Requisições/count: {args.num_requests} | Concorrência: {args.concurrency}")
    print(f"   Counts: {COUNT_SIZES}")

    times_v1, times_v2 = await run_range_benchmark(
        num_requests=args.num_requests,
        concurrency=args.concurrency,
        show_logs=args.show_logs,
    )
    plot_range_results(
        times_v1=times_v1,
        times_v2=times_v2,
        output=Path(__file__).parent / "benchmark_api_result.png",
    )
    return


if __name__ == "__main__":
    asyncio.run(main())

# Exemplos de uso:
#   python benchmark_api.py 
#   python benchmark_api.py --num-requests 5 --concurrency 3
#   python benchmark_api.py --count 1000 --num-requests 20

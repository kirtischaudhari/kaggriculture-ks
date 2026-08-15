"""
benchmark_agent.py — Benchmark our competitive agent against baseline opponents.
"""

import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import warnings
warnings.filterwarnings("ignore")

import kaggle_environments
from kaggle_environments import make
from src.agent import my_agent


def run_benchmark(matches: int = 3):
    print("=" * 65)
    print("   KAGGRICULTURE AGENT BENCHMARK TOURNAMENT")
    print("=" * 65)

    env = make("kaggriculture", debug=True)

    scores_p0 = []
    scores_p1 = []

    for match in range(1, matches + 1):
        print(f"\n--- Match {match}/{matches}: Farm Optimizer (P0) vs Starter Baseline (P1) ---")
        steps = env.run([my_agent, "starter"])
        final = steps[-1]

        r0 = final[0].get("reward", 0.0)
        r1 = final[1].get("reward", 0.0)
        scores_p0.append(r0)
        scores_p1.append(r1)

        print(f"Match {match} Final Results: P0=${r0:,.2f} | P1=${r1:,.2f}")
        diff = r0 - r1
        if diff > 0:
            print(f"  🏆 VICTORY for P0 (+${diff:,.2f}, +{(diff/r1)*100:.1f}%)")
        elif r1 > r0:
            print(f"  ❌ Defeat (P1 won by ${r1 - r0:,.2f})")
        else:
            print("  ⚖️ Tie")

    avg_p0 = sum(scores_p0) / len(scores_p0)
    avg_p1 = sum(scores_p1) / len(scores_p1)

    print("\n" + "=" * 65)
    print("   BENCHMARK SUMMARY")
    print("=" * 65)
    print(f"Average P0 (Farm Optimizer): ${avg_p0:,.2f}")
    print(f"Average P1 (Starter Baseline): ${avg_p1:,.2f}")
    print(f"Average Edge: +${avg_p0 - avg_p1:,.2f} (+{((avg_p0/avg_p1) - 1)*100:.1f}%)")
    print("=" * 65)

    # Save visualizer replay HTML
    html = env.render(mode="html")
    with open("web/official_replay.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("\n[OK] Updated interactive simulation replay: web/official_replay.html")


if __name__ == "__main__":
    run_benchmark(3)

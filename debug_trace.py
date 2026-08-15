"""
debug_trace.py — Step-by-step state debugger for farm optimization.
"""

import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import warnings
warnings.filterwarnings("ignore")

import kaggle_environments
from kaggle_environments import make
from test_100_tile_optimizer import full_100_tile_optimizer

def run_debug():
    env = make("kaggriculture", debug=True)
    steps = env.run([full_100_tile_optimizer, "starter"])

    print(f"Total steps: {len(steps)}")
    for i in range(0, len(steps), 48): # Every 2 days
        step = steps[i]
        obs = step[0].get("observation", {})
        farm = obs.get("farms", [{}])[0]
        priv = obs.get("private", {}) or {}
        market = obs.get("market", {})
        day = obs.get("day", 0)
        hour = obs.get("hour", 0)

        tiles = farm.get("tiles", [])
        plant_count = sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get("kind") == "PLANT")
        weed_count = sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get("kind") == "WEED")
        empty_count = sum(1 for row in tiles for t in row if t is None)

        print(f"Day {day:2d} Hr {hour:2d} | Money: ${farm.get('money', 0):7.1f} | Plants: {plant_count:2d} | Weeds: {weed_count:2d} | Empty: {empty_count:2d} | Shed: {priv.get('shed', {})} | Seeds: {priv.get('seeds', {})} | Carrot Price: ${market.get('prices', {}).get('CARROT', 0):.1f}")

    final = steps[-1]
    print(f"\nFinal reward: P0=${final[0].get('reward', 0):.2f}, P1=${final[1].get('reward', 0):.2f}")

if __name__ == "__main__":
    run_debug()

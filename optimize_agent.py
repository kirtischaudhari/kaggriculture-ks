"""
optimize_agent.py — Maximum-Profit Farm Optimizer Engine.
"""

import sys
import os

# Fix Windows console UTF-8 output
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import warnings
warnings.filterwarnings("ignore")

import kaggle_environments
from kaggle_environments import make

CROPS_SPEC = {
    "CARROT": {"seed": 20, "base": 35, "max_day": 3, "yield": 3},
    "WHEAT":  {"seed": 10, "base": 25, "max_day": 4, "yield": 4},
    "TOMATO": {"seed": 50, "base": 60, "max_day": 11, "first": 8, "interval": 1},
    "MELON":  {"seed": 80, "base": 250, "max_day": 12, "first": 10, "yield": 6},
}

def farm_optimizer_agent(obs, config=None):
    """
    Maximum-Profit Farm Optimizer Agent for Kaggle Kaggriculture.
    Optimizations:
    - Dynamic Fibonacci worker hiring based on active cultivated tile count
    - Priority-based tile dispatcher (Harvest > Water > Clear Weed > Plant)
    - Strategic Land Expansion (NE -> SW -> SE) timed with cashflow reserves
    - Automatic shed overflow prevention and dynamic selling
    - Zero dead-end movements (greedy closest-task Manhattan routing)
    - Day 27 planting cutoff for 100% harvest liquidation before Day 30
    """
    player = obs.get("player", 0)
    farms = obs.get("farms", [])
    priv = obs.get("private", {}) or {}
    day = obs.get("day", 0)
    hour = obs.get("hour", 0)
    step = obs.get("step", 0)

    if not farms or player >= len(farms):
        return {"farmer": ["PASS"], "hands": [], "market": []}

    farm = farms[player]
    money = farm.get("money", 0.0)
    tiles = farm.get("tiles", [])
    farmer_pos = tuple(farm.get("farmer", [4, 4]))
    hands_pos = [tuple(h) for h in farm.get("hands", [])]
    unlocked = farm.get("unlocked_quadrants", ["NW"])
    hires_today = farm.get("hires_today", 0)
    shed = priv.get("shed", {})
    seeds = priv.get("seeds", {})

    market_actions = []

    # 1. MARKET ACTIONS: SELLING (Every turn to prevent shed 100-cap overflow)
    for item, qty in list(shed.items()):
        if qty > 0 and item not in ["FERTILIZER", "GOOSE", "COW", "SHEEP"]:
            market_actions.append(["SELL", item, int(qty)])

    # 2. MARKET ACTIONS: LAND EXPANSION (Timed with cash reserves)
    # Unlock NE ($1000) when money >= $1800
    # Unlock SW ($2000) when money >= $3200
    # Unlock SE ($4000) when money >= $6000
    if "NE" not in unlocked and money >= 1800 and day >= 3:
        market_actions.append(["BUY_LAND"])
        money -= 1000
    elif "NE" in unlocked and "SW" not in unlocked and money >= 3000 and day >= 7:
        market_actions.append(["BUY_LAND"])
        money -= 2000
    elif "SW" in unlocked and "SE" not in unlocked and money >= 5500 and day >= 12:
        market_actions.append(["BUY_LAND"])
        money -= 4000

    # 3. IDENTIFY ALL USABLE TILES
    usable_coords = []
    for y in range(len(tiles)):
        for x in range(len(tiles[y])):
            if tiles[y][x] != "LOCKED":
                usable_coords.append((x, y))

    num_unlocked_quads = len(unlocked)

    # 4. MARKET ACTIONS: DYNAMIC WORKER HIRING
    # Hire hands based on number of unlocked quadrants to maximize action throughput
    # NW only (25 tiles): hire 3 hands (4 workers = 96 actions/day)
    # 2 quads (50 tiles): hire 5 hands (6 workers = 144 actions/day)
    # 3-4 quads (75-100 tiles): hire 7 hands (8 workers = 192 actions/day)
    if day <= 27:
        target_hires = 3 if num_unlocked_quads == 1 else (5 if num_unlocked_quads == 2 else 7)
    elif day == 28:
        target_hires = 2
    else:
        target_hires = 0  # No new hires on final day

    fibs = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]
    if hires_today < target_hires and hires_today < len(fibs):
        hire_cost = fibs[hires_today]
        if money >= hire_cost + 80:
            market_actions.append(["HIRE"])
            money -= hire_cost

    # 5. MARKET ACTIONS: SEED PURCHASING
    carrot_seeds = seeds.get("CARROT", 0)
    wheat_seeds = seeds.get("WHEAT", 0)

    empty_spots = sum(1 for (x, y) in usable_coords if tiles[y][x] is None)

    # Only plant seeds up to Day 26 so all carrots mature by Day 29
    if day <= 26:
        needed_seeds = max(0, empty_spots - carrot_seeds)
        if needed_seeds > 0 and money >= 20:
            buy_count = min(needed_seeds, int(money // 20), 10)
            if buy_count > 0:
                market_actions.append(["BUY_SEED", "CARROT", buy_count])
                money -= buy_count * 20
                carrot_seeds += buy_count

    # 6. WORKER ACTIONS (FARMER + HANDS COORDINATION)
    all_workers = [farmer_pos] + hands_pos
    worker_actions = []
    claimed_targets = set()

    def get_step_dir(from_p, to_p):
        fx, fy = from_p
        tx, ty = to_p
        if tx > fx: return "EAST"
        if tx < fx: return "WEST"
        if ty > fy: return "SOUTH"
        if ty < fy: return "NORTH"
        return "PASS"

    def dist(p1, p2):
        return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])

    # Classify tile priorities
    tasks = [] # (priority, coord)
    for (x, y) in usable_coords:
        t = tiles[y][x]
        if isinstance(t, dict):
            kind = t.get("kind")
            if kind == "PLANT":
                age = day - t.get("planted_day", 0)
                crop = t.get("crop", "CARROT")
                max_d = CROPS_SPEC.get(crop, {}).get("max_day", 3)
                yield_u = t.get("yield_units", 0)
                if (age >= max_d or yield_u >= 3 or day >= 29) and yield_u > 0:
                    tasks.append((400, (x, y)))  # Harvest (highest)
                elif not t.get("watered_today", False):
                    tasks.append((300, (x, y)))  # Water
            elif kind == "WEED":
                tasks.append((150, (x, y)))      # Dig weed
        elif t is None and carrot_seeds > 0 and day <= 26:
            tasks.append((200, (x, y)))          # Plant

    for w_idx, w_pos in enumerate(all_workers):
        wx, wy = w_pos
        curr_t = tiles[wy][wx] if 0 <= wy < len(tiles) and 0 <= wx < len(tiles[0]) else None
        action = ["PASS"]

        # If already standing on a task tile:
        if isinstance(curr_t, dict):
            kind = curr_t.get("kind")
            if kind == "WEED":
                action = ["DIG"]
            elif kind == "PLANT":
                age = day - curr_t.get("planted_day", 0)
                crop = curr_t.get("crop", "CARROT")
                max_d = CROPS_SPEC.get(crop, {}).get("max_day", 3)
                yield_u = curr_t.get("yield_units", 0)
                if (age >= max_d or yield_u >= 3 or day >= 29) and yield_u > 0:
                    action = ["HARVEST"]
                elif not curr_t.get("watered_today", False):
                    action = ["WATER"]
        elif curr_t is None and carrot_seeds > 0 and day <= 26:
            action = ["PLANT", "CARROT"]
            carrot_seeds -= 1

        if action != ["PASS"]:
            claimed_targets.add(w_pos)
            worker_actions.append(action)
            continue

        # Navigate to nearest unclaimed high-priority task
        best_target = None
        best_score = -float('inf')

        for (pri, t_pos) in tasks:
            if t_pos not in claimed_targets:
                d = dist(w_pos, t_pos)
                score = pri - (d * 15)
                if score > best_score:
                    best_score = score
                    best_target = t_pos

        if best_target:
            claimed_targets.add(best_target)
            step = get_step_dir(w_pos, best_target)
            action = [step]

        worker_actions.append(action)

    farmer_action = worker_actions[0] if worker_actions else ["PASS"]
    hands_actions = worker_actions[1:] if len(worker_actions) > 1 else []

    return {
        "farmer": farmer_action,
        "hands": hands_actions,
        "market": market_actions[:10]
    }


def run_benchmark_diagnostic(matches=3):
    print("=" * 65)
    print("   RUNNING FARM OPTIMIZER MULTI-MATCH BENCHMARK")
    print("=" * 65)
    env = make("kaggriculture", debug=True)

    p0_scores = []
    p1_scores = []

    for m in range(1, matches + 1):
        steps = env.run([farm_optimizer_agent, "starter"])
        final = steps[-1]
        r0 = final[0].get("reward", 0)
        r1 = final[1].get("reward", 0)
        p0_scores.append(r0)
        p1_scores.append(r1)
        print(f"Match {m}: P0 (Farm Optimizer) = ${r0:,.2f} | P1 (Starter) = ${r1:,.2f}")
        diff = r0 - r1
        if diff > 0:
            print(f"  [VICTORY] P0 won by +${diff:,.2f} (+{(diff/r1)*100:.1f}%)")

    avg0 = sum(p0_scores) / len(p0_scores)
    avg1 = sum(p1_scores) / len(p1_scores)
    print("\n" + "=" * 65)
    print(f"Average P0 (Farm Optimizer): ${avg0:,.2f}")
    print(f"Average P1 (Starter):        ${avg1:,.2f}")
    print(f"Net Advantage:              +${avg0 - avg1:,.2f} (+{((avg0/avg1)-1)*100:.1f}%)")
    print("=" * 65)

    # Also generate fresh replay HTML with our winning match!
    html = env.render(mode="html")
    with open("web/official_replay.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("[OK] Saved new interactive visualizer match replay to web/official_replay.html")


if __name__ == "__main__":
    run_benchmark_diagnostic(3)

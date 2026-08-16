"""
test_adaptive_arbitrage.py — Adaptive Real-Time Market Arbitrage & Peak Price Maximizer.
"""

import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import warnings
warnings.filterwarnings("ignore")

import kaggle_environments
from kaggle_environments import make

def adaptive_grandmaster_agent(obs, config=None):
    player = obs.get("player", 0)
    farms = obs.get("farms", [])
    priv = obs.get("private", {}) or {}
    day = obs.get("day", 0)
    hour = obs.get("hour", 0)

    if not farms or player >= len(farms):
        return {"farmer": ["PASS"], "hands": [], "market": []}

    farm = farms[player]
    money = farm.get("money", 0.0)
    tiles = farm.get("tiles", [])
    farmer_pos = tuple(farm.get("farmer", [4, 4]))
    hands_pos = [tuple(h) for h in farm.get("hands", [])]
    all_workers = [farmer_pos] + hands_pos
    unlocked = farm.get("unlocked_quadrants", ["NW"])
    hires_today = farm.get("hires_today", 0)
    shed = priv.get("shed", {})
    seeds = priv.get("seeds", {})
    market = obs.get("market", {})
    prices = market.get("prices", {})

    market_actions = []

    # -------------------------------------------------------------
    # 1. ADAPTIVE SHED LIQUIDATION (Peak Price Arbitrage)
    # Stagger sales when inventory is high; flush 100% in late game
    # -------------------------------------------------------------
    for item, qty in list(shed.items()):
        if qty > 0 and item not in ["FERTILIZER", "GOOSE", "COW", "SHEEP"]:
            p = prices.get(item, 0)
            if day >= 28:
                sell_amt = int(qty)
            elif item == "MELON" and p >= 220:
                sell_amt = min(int(qty), 25)
            elif item == "CARROT":
                sell_amt = min(int(qty), 35)
            else:
                sell_amt = min(int(qty), 25)

            if sell_amt > 0:
                market_actions.append(["SELL", item, sell_amt])

    # -------------------------------------------------------------
    # 2. STRATEGIC QUADRANT EXPANSION (NE on Day 3-10)
    # -------------------------------------------------------------
    if "NE" not in unlocked and money >= 1150 and 3 <= day <= 10:
        market_actions.append(["BUY_LAND"])
        money -= 1000

    # -------------------------------------------------------------
    # 3. GET ACCESSIBLE TILES
    # -------------------------------------------------------------
    usable_coords = []
    for y in range(len(tiles)):
        for x in range(len(tiles[y])):
            if tiles[y][x] != "LOCKED":
                usable_coords.append((x, y))

    num_quads = len(unlocked)

    # -------------------------------------------------------------
    # 4. HIRE OPTIMAL WORKFORCE (4 hands NW, 7 hands NE)
    # -------------------------------------------------------------
    if day <= 26:
        target_hires = 4 if num_quads == 1 else 7
    elif day == 27:
        target_hires = 4
    elif day == 28:
        target_hires = 1
    else:
        target_hires = 0

    fibs = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]
    if hires_today < target_hires and hires_today < len(fibs):
        hire_cost = fibs[hires_today]
        if money >= hire_cost + 40:
            market_actions.append(["HIRE"])
            money -= hire_cost

    # -------------------------------------------------------------
    # 5. DIVERSIFIED SEED PROCUREMENT (Heavy Melon Sprints + Fast Carrots)
    # -------------------------------------------------------------
    carrot_seeds = seeds.get("CARROT", 0)
    melon_seeds = seeds.get("MELON", 0)

    planted_melons = sum(1 for (x, y) in usable_coords if isinstance(tiles[y][x], dict) and tiles[y][x].get("crop") == "MELON")
    empty_spots = sum(1 for (x, y) in usable_coords if tiles[y][x] is None)
    can_plant_now = (hour <= 18 and day <= 26)

    if can_plant_now:
        # High value Melons early (up to 12 on Day 0-6, up to 16 on Day 12-16)
        target_m = 12 if day <= 6 else (16 if 12 <= day <= 16 else 0)
        if target_m > 0 and (planted_melons + melon_seeds) < target_m and money >= 240 and empty_spots > 4:
            buy_m = min(target_m - planted_melons - melon_seeds, empty_spots, int(money // 80))
            if buy_m > 0:
                market_actions.append(["BUY_SEED", "MELON", buy_m])
                money -= buy_m * 80
                melon_seeds += buy_m

        # Fast Carrots (rapid 3-day turnaround cycles)
        needed_c = max(0, empty_spots - carrot_seeds - melon_seeds)
        if needed_c > 0 and money >= 20:
            buy_c = min(needed_c, int(money // 20))
            if buy_c > 0:
                market_actions.append(["BUY_SEED", "CARROT", buy_c])
                money -= buy_c * 20

    # -------------------------------------------------------------
    # 6. ZERO-REST WORKER DISPATCHER
    # Strict priority: Water (1000) > Dig (800) > Harvest (600) > Plant (300)
    # -------------------------------------------------------------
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

    water_jobs = []
    harvest_jobs = []
    dig_jobs = []
    plant_jobs = []

    for (x, y) in usable_coords:
        t = tiles[y][x]
        if isinstance(t, dict):
            kind = t.get("kind")
            if kind == "PLANT":
                age = day - t.get("planted_day", 0)
                yield_u = t.get("yield_units", 0)
                watered = t.get("watered_today", False)
                crop = t.get("crop", "CARROT")
                max_d = 12 if crop == "MELON" else 3

                is_ready = (age >= max_d or yield_u >= 3 or day >= 29) and yield_u > 0

                if not watered:
                    water_jobs.append((x, y))
                elif is_ready:
                    harvest_jobs.append((x, y))
            elif kind == "WEED":
                dig_jobs.append((x, y))
        elif t is None and can_plant_now and (carrot_seeds > 0 or melon_seeds > 0):
            plant_jobs.append((x, y))

    for w_pos in all_workers:
        wx, wy = w_pos
        curr_t = tiles[wy][wx] if 0 <= wy < 10 and 0 <= wx < 10 else None
        act = ["PASS"]

        # Step 1: Immediate in-place tile action
        if isinstance(curr_t, dict):
            kind = curr_t.get("kind")
            if kind == "WEED":
                act = ["DIG"]
            elif kind == "PLANT":
                crop = curr_t.get("crop", "CARROT")
                age = day - curr_t.get("planted_day", 0)
                yield_u = curr_t.get("yield_units", 0)
                watered = curr_t.get("watered_today", False)
                max_d = 12 if crop == "MELON" else 3
                is_ready = (age >= max_d or yield_u >= 3 or day >= 29) and yield_u > 0

                if not watered:
                    act = ["WATER"]
                elif is_ready:
                    act = ["HARVEST"]
        elif curr_t is None and curr_t != "LOCKED" and can_plant_now:
            if melon_seeds > 0:
                act = ["PLANT", "MELON"]
                melon_seeds -= 1
            elif carrot_seeds > 0:
                act = ["PLANT", "CARROT"]
                carrot_seeds -= 1

        if act != ["PASS"]:
            claimed_targets.add(w_pos)
            worker_actions.append(act)
            continue

        # Step 2: Target best open job
        best_target = None
        best_score = -float('inf')

        for t_pos in water_jobs:
            if t_pos not in claimed_targets:
                s = 1000 - dist(w_pos, t_pos) * 10
                if s > best_score:
                    best_score = s
                    best_target = t_pos

        for t_pos in dig_jobs:
            if t_pos not in claimed_targets:
                s = 800 - dist(w_pos, t_pos) * 10
                if s > best_score:
                    best_score = s
                    best_target = t_pos

        for t_pos in harvest_jobs:
            if t_pos not in claimed_targets:
                s = 600 - dist(w_pos, t_pos) * 10
                if s > best_score:
                    best_score = s
                    best_target = t_pos

        for t_pos in plant_jobs:
            if t_pos not in claimed_targets:
                s = 300 - dist(w_pos, t_pos) * 10
                if s > best_score:
                    best_score = s
                    best_target = t_pos

        if not best_target:
            empty_tiles = [(x, y) for (x, y) in usable_coords if tiles[y][x] is None and (x, y) not in claimed_targets]
            if empty_tiles:
                best_target = min(empty_tiles, key=lambda p: dist(w_pos, p))
            else:
                best_target = (4, 4)

        if best_target and best_target != w_pos:
            claimed_targets.add(best_target)
            step_act = get_step_dir(w_pos, best_target)
            act = [step_act]

        worker_actions.append(act)

    farmer_act = worker_actions[0] if worker_actions else ["PASS"]
    hands_act = worker_actions[1:] if len(worker_actions) > 1 else []

    return {
        "farmer": farmer_act,
        "hands": hands_act,
        "market": market_actions[:10]
    }


def run_test():
    print("=" * 65)
    print("   TESTING ADAPTIVE ARBITRAGE GRANDMASTER AGENT")
    print("=" * 65)
    env = make("kaggriculture", debug=True)
    steps = env.run([adaptive_grandmaster_agent, "starter"])
    final = steps[-1]
    r0 = final[0].get("reward", 0)
    r1 = final[1].get("reward", 0)

    print(f"\nFinal Results:")
    print(f"  P0 (Adaptive Grandmaster): ${r0:,.2f}")
    print(f"  P1 (Starter Baseline):      ${r1:,.2f}")
    diff = r0 - r1
    print(f"  Advantage: +${diff:,.2f} (+{(diff/r1)*100:.1f}%)")

    html = env.render(mode="html")
    with open("web/official_replay.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("[OK] Saved replay HTML to web/official_replay.html")

if __name__ == "__main__":
    run_test()

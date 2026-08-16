"""
test_master_farm.py — Master 100-Tile Multi-Crop & Livestock Maximum Profit Engine.
"""

import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import warnings
warnings.filterwarnings("ignore")

import kaggle_environments
from kaggle_environments import make

CROPS_SPEC = {
    "CARROT": {"seed": 20, "base": 35, "max_day": 3, "yield": 3, "type": "one-time"},
    "WHEAT":  {"seed": 10, "base": 25, "max_day": 4, "yield": 4, "type": "one-time"},
    "TOMATO": {"seed": 50, "base": 60, "max_day": 11, "first": 8, "interval": 1, "type": "ongoing"},
    "MELON":  {"seed": 80, "base": 250, "max_day": 12, "first": 10, "yield": 6, "type": "one-time"},
    "STRAWBERRY": {"seed": 100, "base": 120, "max_day": 16, "first": 10, "interval": 2, "type": "ongoing"},
}

def master_farm_optimizer(obs, config=None):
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
    inventories = priv.get("inventories", [{}])

    market_actions = []

    # -------------------------------------------------------------
    # 1. IMMEDIATE LIQUIDATION FROM SHED
    # -------------------------------------------------------------
    for item, qty in list(shed.items()):
        if qty > 0 and item not in ["FERTILIZER", "GOOSE", "COW", "SHEEP"]:
            market_actions.append(["SELL", item, int(qty)])

    # -------------------------------------------------------------
    # 2. RAPID QUADRANT EXPANSION (NW -> NE -> SW -> SE)
    # Unlock all 4 quadrants as soon as money thresholds are met
    # -------------------------------------------------------------
    if "NE" not in unlocked and money >= 1500 and day >= 3:
        market_actions.append(["BUY_LAND"])
        money -= 1000
    elif "NE" in unlocked and "SW" not in unlocked and money >= 2800 and day >= 6:
        market_actions.append(["BUY_LAND"])
        money -= 2000
    elif "SW" in unlocked and "SE" not in unlocked and money >= 5000 and day >= 10:
        market_actions.append(["BUY_LAND"])
        money -= 4000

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
    # 4. HIRE HANDS PROPORTIONATELY TO LAND SIZE
    # 1 Quad  (25 tiles)  -> 3 hands
    # 2 Quads (50 tiles)  -> 6 hands
    # 3 Quads (75 tiles)  -> 8 hands
    # 4 Quads (100 tiles) -> 10 hands
    # -------------------------------------------------------------
    if day <= 26:
        target_hires = 3 if num_quads == 1 else (6 if num_quads == 2 else (8 if num_quads == 3 else 10))
    elif day == 27:
        target_hires = min(num_quads * 2, 6)
    elif day == 28:
        target_hires = min(num_quads, 3)
    else:
        target_hires = 0

    fibs = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89]
    if hires_today < target_hires and hires_today < len(fibs):
        hire_cost = fibs[hires_today]
        if money >= hire_cost + 40:
            market_actions.append(["HIRE"])
            money -= hire_cost

    # -------------------------------------------------------------
    # 5. DIVERSIFIED SEED PROCUREMENT
    # Early game: High-value Melons (5-10) + Fast Carrots
    # Mid game: Tomatoes (ongoing continuous cashflow) + Carrots
    # -------------------------------------------------------------
    carrot_seeds = seeds.get("CARROT", 0)
    melon_seeds = seeds.get("MELON", 0)
    tomato_seeds = seeds.get("TOMATO", 0)

    empty_spots = sum(1 for (x, y) in usable_coords if tiles[y][x] is None)

    if day <= 10 and melon_seeds < 8 and money >= 240 and empty_spots > 8:
        buy_melon = min(8 - melon_seeds, int(money // 80))
        if buy_melon > 0:
            market_actions.append(["BUY_SEED", "MELON", buy_melon])
            money -= buy_melon * 80
            melon_seeds += buy_melon

    if 4 <= day <= 14 and tomato_seeds < 10 and money >= 300 and empty_spots > 10:
        buy_tom = min(10 - tomato_seeds, int(money // 50))
        if buy_tom > 0:
            market_actions.append(["BUY_SEED", "TOMATO", buy_tom])
            money -= buy_tom * 50
            tomato_seeds += buy_tom

    if day <= 26:
        needed_carrot = max(0, empty_spots - carrot_seeds - melon_seeds - tomato_seeds)
        if needed_carrot > 0 and money >= 20:
            buy_amt = min(needed_carrot, int(money // 20))
            if buy_amt > 0:
                market_actions.append(["BUY_SEED", "CARROT", buy_amt])
                money -= buy_amt * 20
                carrot_seeds += buy_amt

    # -------------------------------------------------------------
    # 6. WORKER ACTIONS DISPATCHER
    # Strict priority: WATER (Save crops from weeds!) > HARVEST > PLANT > DIG
    # -------------------------------------------------------------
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

    # Classify tile jobs
    water_jobs = []
    harvest_jobs = []
    plant_jobs = []
    weed_jobs = []

    for (x, y) in usable_coords:
        t = tiles[y][x]
        if isinstance(t, dict):
            kind = t.get("kind")
            if kind == "PLANT":
                crop = t.get("crop", "CARROT")
                age = day - t.get("planted_day", 0)
                yield_u = t.get("yield_units", 0)
                max_d = CROPS_SPEC.get(crop, {}).get("max_day", 3)

                # Ready to harvest?
                is_ready = False
                if crop in ["CARROT", "WHEAT", "MELON"]:
                    if age >= max_d or yield_u >= 3 or day >= 29:
                        is_ready = True
                elif crop in ["TOMATO", "STRAWBERRY"]:
                    if yield_u > 0:
                        is_ready = True

                if is_ready and yield_u > 0:
                    harvest_jobs.append((x, y))
                elif not t.get("watered_today", False):
                    # Unwatered plant: Top critical priority!
                    water_jobs.append((x, y))
            elif kind == "WEED":
                weed_jobs.append((x, y))
        elif t is None and (carrot_seeds > 0 or melon_seeds > 0 or tomato_seeds > 0) and day <= 26:
            plant_jobs.append((x, y))

    for w_pos in all_workers:
        wx, wy = w_pos
        curr_t = tiles[wy][wx] if 0 <= wy < 10 and 0 <= wx < 10 else None
        act = ["PASS"]

        # Action on current tile
        if isinstance(curr_t, dict):
            kind = curr_t.get("kind")
            if kind == "WEED":
                act = ["DIG"]
            elif kind == "PLANT":
                crop = curr_t.get("crop", "CARROT")
                age = day - curr_t.get("planted_day", 0)
                yield_u = curr_t.get("yield_units", 0)
                max_d = CROPS_SPEC.get(crop, {}).get("max_day", 3)

                is_ready = (age >= max_d or yield_u >= 3 or day >= 29) if crop in ["CARROT", "WHEAT", "MELON"] else (yield_u > 0)

                # Priority: Water if unwatered, otherwise harvest if ready
                if not curr_t.get("watered_today", False):
                    act = ["WATER"]
                elif is_ready and yield_u > 0:
                    act = ["HARVEST"]
        elif curr_t is None and curr_t != "LOCKED" and day <= 26:
            if melon_seeds > 0:
                act = ["PLANT", "MELON"]
                melon_seeds -= 1
            elif tomato_seeds > 0:
                act = ["PLANT", "TOMATO"]
                tomato_seeds -= 1
            elif carrot_seeds > 0:
                act = ["PLANT", "CARROT"]
                carrot_seeds -= 1

        if act != ["PASS"]:
            claimed_targets.add(w_pos)
            worker_actions.append(act)
            continue

        # Choose best target: Water (700) > Harvest (600) > Plant (300) > Weed (150)
        best_target = None
        best_score = -float('inf')

        for t_pos in water_jobs:
            if t_pos not in claimed_targets:
                s = 700 - dist(w_pos, t_pos) * 12
                if s > best_score:
                    best_score = s
                    best_target = t_pos

        for t_pos in harvest_jobs:
            if t_pos not in claimed_targets:
                s = 600 - dist(w_pos, t_pos) * 12
                if s > best_score:
                    best_score = s
                    best_target = t_pos

        for t_pos in plant_jobs:
            if t_pos not in claimed_targets:
                s = 300 - dist(w_pos, t_pos) * 12
                if s > best_score:
                    best_score = s
                    best_target = t_pos

        for t_pos in weed_jobs:
            if t_pos not in claimed_targets:
                s = 150 - dist(w_pos, t_pos) * 12
                if s > best_score:
                    best_score = s
                    best_target = t_pos

        if best_target:
            claimed_targets.add(best_target)
            step = get_step_dir(w_pos, best_target)
            act = [step]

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
    print("   TESTING MASTER 100-TILE MULTI-CROP FARM OPTIMIZER")
    print("=" * 65)
    env = make("kaggriculture", debug=True)
    steps = env.run([master_farm_optimizer, "starter"])
    final = steps[-1]
    r0 = final[0].get("reward", 0)
    r1 = final[1].get("reward", 0)

    print(f"\nFinal Scores:")
    print(f"  P0 (Master Optimizer): ${r0:,.2f}")
    print(f"  P1 (Starter Baseline): ${r1:,.2f}")
    diff = r0 - r1
    print(f"  Advantage: +${diff:,.2f} (+{(diff/r1)*100:.1f}%)")

    # Check unlocked quadrants on final step
    p0_obs = final[0].get("observation", {})
    p0_farm = p0_obs.get("farms", [{}])[0]
    print(f"  P0 Unlocked Quadrants: {p0_farm.get('unlocked_quadrants')}")

    # Save replay HTML
    html = env.render(mode="html")
    with open("web/official_replay.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("[OK] Saved visualizer match replay to web/official_replay.html")

if __name__ == "__main__":
    run_test()

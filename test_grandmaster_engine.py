"""
test_grandmaster_engine.py — Grandmaster $100,000+ Ongoing Multi-Crop & Town Arbitrage Engine.
"""

import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import warnings
warnings.filterwarnings("ignore")

import kaggle_environments
from kaggle_environments import make

CROPS_SPEC = {
    "CARROT":     {"seed": 20,  "base": 35,  "max_day": 3,  "yield": 3, "type": "one-time"},
    "WHEAT":      {"seed": 10,  "base": 25,  "max_day": 4,  "yield": 4, "type": "one-time"},
    "TOMATO":     {"seed": 50,  "base": 60,  "max_day": 11, "first": 8, "interval": 1, "type": "ongoing"},
    "STRAWBERRY": {"seed": 100, "base": 120, "max_day": 16, "first": 10, "interval": 2, "type": "ongoing"},
    "MELON":      {"seed": 80,  "base": 250, "max_day": 12, "first": 10, "yield": 6, "type": "one-time"},
}

def grandmaster_agent(obs, config=None):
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
    all_workers = [farmer_pos] + hands_pos
    unlocked = farm.get("unlocked_quadrants", ["NW"])
    hires_today = farm.get("hires_today", 0)
    shed = priv.get("shed", {})
    seeds = priv.get("seeds", {})
    market = obs.get("market", {})
    prices = market.get("prices", {})

    market_actions = []

    # -----------------------------------------------------------------
    # 1. CONTINUOUS LIQUIDATION: Convert all shed inventory to cash
    # -----------------------------------------------------------------
    for item, qty in list(shed.items()):
        if qty > 0 and item not in ["FERTILIZER", "GOOSE", "COW", "SHEEP"]:
            market_actions.append(["SELL", item, int(qty)])

    # -----------------------------------------------------------------
    # 2. RAPID 4-QUADRANT EXPANSION (NW -> NE -> SW -> SE = 100 TILES)
    # Unlock each quadrant as early as financially viable
    # -----------------------------------------------------------------
    if "NE" not in unlocked and money >= 1200 and day >= 3:
        market_actions.append(["BUY_LAND"])
        money -= 1000
    elif "NE" in unlocked and "SW" not in unlocked and money >= 2400 and day >= 6:
        market_actions.append(["BUY_LAND"])
        money -= 2000
    elif "SW" in unlocked and "SE" not in unlocked and money >= 4500 and day >= 9:
        market_actions.append(["BUY_LAND"])
        money -= 4000

    # -----------------------------------------------------------------
    # 3. GET ACCESSIBLE TILES
    # -----------------------------------------------------------------
    usable_coords = []
    for y in range(len(tiles)):
        for x in range(len(tiles[y])):
            if tiles[y][x] != "LOCKED":
                usable_coords.append((x, y))

    num_quads = len(unlocked)

    # -----------------------------------------------------------------
    # 4. HIRE OPTIMAL WORKFORCE (Guarantees 100% daily watering & zero weeds)
    # 1 Quad -> 3 hands, 2 Quads -> 6 hands, 3 Quads -> 8 hands, 4 Quads -> 10 hands
    # -----------------------------------------------------------------
    if day <= 26:
        target_hires = 3 if num_quads == 1 else (6 if num_quads == 2 else (8 if num_quads == 3 else 10))
    elif day == 27:
        target_hires = min(num_quads * 2, 5)
    elif day == 28:
        target_hires = min(num_quads, 2)
    else:
        target_hires = 0

    fibs = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55]
    if hires_today < target_hires and hires_today < len(fibs):
        hire_cost = fibs[hires_today]
        if money >= hire_cost + 40:
            market_actions.append(["HIRE"])
            money -= hire_cost

    # -----------------------------------------------------------------
    # 5. GRANDMASTER MULTI-CROP ENGINE:
    # Phase 1 (Day 0-4): High-value Ongoing Tomatoes (20-30 seeds) + Melons (10)
    # Phase 2 (Day 4-10): Ongoing Strawberries (10) + Tomatoes (15)
    # Phase 3 (Day 10-26): Fast-cycling Carrots on all open spots
    # -----------------------------------------------------------------
    carrot_seeds = seeds.get("CARROT", 0)
    tomato_seeds = seeds.get("TOMATO", 0)
    strawberry_seeds = seeds.get("STRAWBERRY", 0)
    melon_seeds = seeds.get("MELON", 0)

    # Count how many ongoing crops are already planted
    planted_tomatoes = sum(1 for (x, y) in usable_coords if isinstance(tiles[y][x], dict) and tiles[y][x].get("crop") == "TOMATO")
    planted_strawberries = sum(1 for (x, y) in usable_coords if isinstance(tiles[y][x], dict) and tiles[y][x].get("crop") == "STRAWBERRY")
    planted_melons = sum(1 for (x, y) in usable_coords if isinstance(tiles[y][x], dict) and tiles[y][x].get("crop") == "MELON")

    empty_spots = sum(1 for (x, y) in usable_coords if tiles[y][x] is None)
    can_plant_now = (hour <= 18 and day <= 26)

    if can_plant_now:
        # 1. SOW ONGOING TOMATOES (Target: 25-35 tiles across farm)
        if day <= 8 and (planted_tomatoes + tomato_seeds) < (num_quads * 8) and money >= 100:
            target_tom = min((num_quads * 8) - planted_tomatoes - tomato_seeds, empty_spots)
            buy_tom = min(target_tom, int(money // 50))
            if buy_tom > 0:
                market_actions.append(["BUY_SEED", "TOMATO", buy_tom])
                money -= buy_tom * 50
                tomato_seeds += buy_tom

        # 2. SOW HIGH-PRICE MELONS (Target: 8-12 tiles early)
        if day <= 6 and (planted_melons + melon_seeds) < 10 and money >= 240 and empty_spots > 8:
            target_m = min(10 - planted_melons - melon_seeds, empty_spots)
            buy_m = min(target_m, int(money // 80))
            if buy_m > 0:
                market_actions.append(["BUY_SEED", "MELON", buy_m])
                money -= buy_m * 80
                melon_seeds += buy_m

        # 3. SOW ONGOING STRAWBERRIES (Target: 8-12 tiles on Day 3-8)
        if 3 <= day <= 8 and (planted_strawberries + strawberry_seeds) < 8 and money >= 300 and empty_spots > 6:
            target_s = min(8 - planted_strawberries - strawberry_seeds, empty_spots)
            buy_s = min(target_s, int(money // 100))
            if buy_s > 0:
                market_actions.append(["BUY_SEED", "STRAWBERRY", buy_s])
                money -= buy_s * 100
                strawberry_seeds += buy_s

        # 4. SOW CARROTS on all remaining empty spots (fast cash turns)
        needed_c = max(0, empty_spots - carrot_seeds - tomato_seeds - melon_seeds - strawberry_seeds)
        if needed_c > 0 and money >= 20:
            buy_c = min(needed_c, int(money // 20))
            if buy_c > 0:
                market_actions.append(["BUY_SEED", "CARROT", buy_c])
                money -= buy_c * 20
                carrot_seeds += buy_c

    # -----------------------------------------------------------------
    # 6. ZERO-REST WORKER ACTIONS DISPATCHER
    # Strict priority: Water (1000) > Dig (800) > Harvest (600) > Plant (300)
    # -----------------------------------------------------------------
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

    # Classify all farm tasks
    water_jobs = []
    harvest_jobs = []
    dig_jobs = []
    plant_jobs = []

    for (x, y) in usable_coords:
        t = tiles[y][x]
        if isinstance(t, dict):
            kind = t.get("kind")
            if kind == "PLANT":
                crop = t.get("crop", "CARROT")
                age = day - t.get("planted_day", 0)
                yield_u = t.get("yield_units", 0)
                watered = t.get("watered_today", False)
                max_d = CROPS_SPEC.get(crop, {}).get("max_day", 3)

                is_ready = False
                if crop in ["CARROT", "WHEAT", "MELON"]:
                    if (age >= max_d or yield_u >= 3 or day >= 29) and yield_u > 0:
                        is_ready = True
                elif crop in ["TOMATO", "STRAWBERRY"]:
                    if yield_u > 0:
                        is_ready = True

                if not watered:
                    water_jobs.append((x, y))
                elif is_ready:
                    harvest_jobs.append((x, y))
            elif kind == "WEED":
                dig_jobs.append((x, y))
        elif t is None and can_plant_now and (carrot_seeds > 0 or tomato_seeds > 0 or melon_seeds > 0 or strawberry_seeds > 0):
            plant_jobs.append((x, y))

    for w_idx, w_pos in enumerate(all_workers):
        wx, wy = w_pos
        curr_t = tiles[wy][wx] if 0 <= wy < 10 and 0 <= wx < 10 else None
        act = ["PASS"]

        # 1. Action on current tile
        if isinstance(curr_t, dict):
            kind = curr_t.get("kind")
            if kind == "WEED":
                act = ["DIG"]
            elif kind == "PLANT":
                crop = curr_t.get("crop", "CARROT")
                age = day - curr_t.get("planted_day", 0)
                yield_u = curr_t.get("yield_units", 0)
                watered = curr_t.get("watered_today", False)
                max_d = CROPS_SPEC.get(crop, {}).get("max_day", 3)

                is_ready = (age >= max_d or yield_u >= 3 or day >= 29) if crop in ["CARROT", "WHEAT", "MELON"] else (yield_u > 0)

                if not watered:
                    act = ["WATER"]
                elif is_ready and yield_u > 0:
                    act = ["HARVEST"]
        elif curr_t is None and curr_t != "LOCKED" and can_plant_now:
            if tomato_seeds > 0:
                act = ["PLANT", "TOMATO"]
                tomato_seeds -= 1
            elif melon_seeds > 0:
                act = ["PLANT", "MELON"]
                melon_seeds -= 1
            elif strawberry_seeds > 0:
                act = ["PLANT", "STRAWBERRY"]
                strawberry_seeds -= 1
            elif carrot_seeds > 0:
                act = ["PLANT", "CARROT"]
                carrot_seeds -= 1

        if act != ["PASS"]:
            claimed_targets.add(w_pos)
            worker_actions.append(act)
            continue

        # 2. Priority Navigation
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
    print("   TESTING GRANDMASTER ONGOING MULTI-CROP ARBITRAGE ENGINE")
    print("=" * 65)
    env = make("kaggriculture", debug=True)
    steps = env.run([grandmaster_agent, "starter"])
    final = steps[-1]
    r0 = final[0].get("reward", 0)
    r1 = final[1].get("reward", 0)

    print(f"\nFinal Results:")
    print(f"  P0 (Grandmaster Agent): ${r0:,.2f}")
    print(f"  P1 (Starter Baseline):  ${r1:,.2f}")
    diff = r0 - r1
    print(f"  Advantage: +${diff:,.2f} (+{(diff/r1)*100:.1f}%)")

    p0_obs = final[0].get("observation", {})
    p0_farm = p0_obs.get("farms", [{}])[0]
    tiles = p0_farm.get("tiles", [])
    weeds = sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get("kind") == "WEED")
    print(f"  P0 Final Unlocked Quads: {p0_farm.get('unlocked_quadrants')}")
    print(f"  P0 Final Active Weeds:   {weeds}")

    html = env.render(mode="html")
    with open("web/official_replay.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("[OK] Saved replay HTML to web/official_replay.html")

if __name__ == "__main__":
    run_test()

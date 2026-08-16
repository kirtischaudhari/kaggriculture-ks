"""
test_lackmind_crusher.py — The 100-Tile Quad-Expansion Army Engine designed to crush full-farm opponents.
Unlocks all 4 quadrants, plants 100% of all 100 tiles every turn, deploys 15 helping hands.
"""

import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import warnings
warnings.filterwarnings("ignore")

import kaggle_environments
from kaggle_environments import make

def quad_expansion_army_agent(obs, config=None):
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
    # 1. TOTAL CONTINUOUS LIQUIDATION (Zero Shed Cap Overflow)
    # -------------------------------------------------------------
    for item, qty in list(shed.items()):
        if qty > 0 and item not in ["FERTILIZER", "GOOSE", "COW", "SHEEP"]:
            sell_amt = int(qty) if day >= 28 else min(int(qty), 30)
            if sell_amt > 0:
                market_actions.append(["SELL", item, sell_amt])

    # -------------------------------------------------------------
    # 2. PROGRESSIVE 4-QUADRANT EXPANSION (NW -> NE -> SW -> SE = 100 TILES!)
    # -------------------------------------------------------------
    num_quads = len(unlocked)
    if "NE" not in unlocked and money >= 1050 and day <= 8:
        market_actions.append(["BUY_LAND"])
        money -= 1000
    elif "SW" not in unlocked and "NE" in unlocked and money >= 2100 and day <= 15:
        market_actions.append(["BUY_LAND"])
        money -= 2000
    elif "SE" not in unlocked and "SW" in unlocked and money >= 4100 and day <= 20:
        market_actions.append(["BUY_LAND"])
        money -= 4000

    # -------------------------------------------------------------
    # 3. GET ACCESSIBLE TILES
    # -------------------------------------------------------------
    usable_coords = [(x, y) for y in range(len(tiles)) for x in range(len(tiles[y])) if tiles[y][x] != "LOCKED"]
    total_usable = len(usable_coords)

    # -------------------------------------------------------------
    # 4. SCALE LARGE 12-15 WORKER ARMY (Waters entire farm every morning!)
    # -------------------------------------------------------------
    if day <= 26:
        if num_quads == 1:
            target_hires = 5
        elif num_quads == 2:
            target_hires = 9
        elif num_quads == 3:
            target_hires = 12
        else:
            target_hires = 15
    elif day == 27:
        target_hires = 6
    elif day == 28:
        target_hires = 2
    else:
        target_hires = 0

    fibs = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610]
    if hires_today < target_hires and hires_today < len(fibs):
        hire_cost = fibs[hires_today]
        if money >= hire_cost + 40:
            market_actions.append(["HIRE"])
            money -= hire_cost

    # -------------------------------------------------------------
    # 5. AGGRESSIVE BULK SEED SOWING (100% Full-Farm Utilization)
    # -------------------------------------------------------------
    carrot_seeds = seeds.get("CARROT", 0)
    tomato_seeds = seeds.get("TOMATO", 0)
    strawberry_seeds = seeds.get("STRAWBERRY", 0)
    wheat_seeds = seeds.get("WHEAT", 0)
    melon_seeds = seeds.get("MELON", 0)

    planted_tomatoes = sum(1 for (x, y) in usable_coords if isinstance(tiles[y][x], dict) and tiles[y][x].get("crop") == "TOMATO")
    planted_strawberries = sum(1 for (x, y) in usable_coords if isinstance(tiles[y][x], dict) and tiles[y][x].get("crop") == "STRAWBERRY")
    planted_wheat = sum(1 for (x, y) in usable_coords if isinstance(tiles[y][x], dict) and tiles[y][x].get("crop") == "WHEAT")
    planted_melons = sum(1 for (x, y) in usable_coords if isinstance(tiles[y][x], dict) and tiles[y][x].get("crop") == "MELON")
    empty_spots = sum(1 for (x, y) in usable_coords if tiles[y][x] is None)

    can_plant_now = (hour <= 19 and day <= 27)

    if can_plant_now:
        # A. Ongoing Tomatoes (Up to 12 tiles on Day 0-5) -> yields fruit daily through Day 30!
        if day <= 5 and (planted_tomatoes + tomato_seeds) < 12 and money >= 80 and empty_spots > 2:
            buy_t = min(12 - planted_tomatoes - tomato_seeds, empty_spots, int(money // 40))
            if buy_t > 0:
                market_actions.append(["BUY_SEED", "TOMATO", buy_t])
                money -= buy_t * 40
                tomato_seeds += buy_t
                empty_spots -= buy_t

        # B. Ongoing Strawberries (Up to 10 tiles on Day 0-5) -> yields fruit daily through Day 30!
        if day <= 5 and (planted_strawberries + strawberry_seeds) < 10 and money >= 120 and empty_spots > 2:
            buy_s = min(10 - planted_strawberries - strawberry_seeds, empty_spots, int(money // 60))
            if buy_s > 0:
                market_actions.append(["BUY_SEED", "STRAWBERRY", buy_s])
                money -= buy_s * 60
                strawberry_seeds += buy_s
                empty_spots -= buy_s

        # C. Melons for explosive bulk profits (Up to 12 early, up to 24 post-expansion)
        target_m = 10 if day <= 6 else (20 if 12 <= day <= 17 else 0)
        if target_m > 0 and (planted_melons + melon_seeds) < target_m and money >= 240 and empty_spots > 3:
            buy_m = min(target_m - planted_melons - melon_seeds, empty_spots, int(money // 80))
            if buy_m > 0:
                market_actions.append(["BUY_SEED", "MELON", buy_m])
                money -= buy_m * 80
                melon_seeds += buy_m
                empty_spots -= buy_m

        # D. Rapid-Cycling Carrots: BUY IN BULK TO FILL EVERY SINGLE EMPTY TILE!
        total_seeds_held = carrot_seeds + tomato_seeds + strawberry_seeds + wheat_seeds + melon_seeds
        needed_c = max(0, empty_spots - total_seeds_held)
        if needed_c > 0 and money >= 20:
            buy_c = min(needed_c, int(money // 20))
            if buy_c > 0:
                market_actions.append(["BUY_SEED", "CARROT", buy_c])
                money -= buy_c * 20

    # -------------------------------------------------------------
    # 6. ZERO-REST WORKER DISPATCHER
    # Strict Priority: Water (1000) > Dig (800) > Harvest (600) > Plant (300)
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
                crop = t.get("crop", "CARROT")
                age = day - t.get("planted_day", 0)
                yield_u = t.get("yield_units", 0)
                watered = t.get("watered_today", False)

                if crop in ["TOMATO", "STRAWBERRY"]:
                    is_ready = (yield_u >= 1)
                elif crop == "MELON":
                    is_ready = (age >= 10 or yield_u >= 3 or day >= 29) and yield_u > 0
                elif crop == "WHEAT":
                    is_ready = (age >= 4 or yield_u >= 3 or day >= 29) and yield_u > 0
                else: # CARROT
                    is_ready = (age >= 3 or yield_u >= 3 or day >= 29) and yield_u > 0

                if not watered:
                    water_jobs.append((x, y))
                elif is_ready:
                    harvest_jobs.append((x, y))
            elif kind == "WEED":
                dig_jobs.append((x, y))
        elif t is None and can_plant_now and (carrot_seeds > 0 or tomato_seeds > 0 or strawberry_seeds > 0 or melon_seeds > 0):
            plant_jobs.append((x, y))

    for w_pos in all_workers:
        wx, wy = w_pos
        curr_t = tiles[wy][wx] if 0 <= wy < 10 and 0 <= wx < 10 else None
        act = ["PASS"]

        # Immediate in-place tile action
        if isinstance(curr_t, dict):
            kind = curr_t.get("kind")
            if kind == "WEED":
                act = ["DIG"]
            elif kind == "PLANT":
                crop = curr_t.get("crop", "CARROT")
                age = day - curr_t.get("planted_day", 0)
                yield_u = curr_t.get("yield_units", 0)
                watered = curr_t.get("watered_today", False)

                if crop in ["TOMATO", "STRAWBERRY"]:
                    is_ready = (yield_u >= 1)
                elif crop == "MELON":
                    is_ready = (age >= 10 or yield_u >= 3 or day >= 29) and yield_u > 0
                elif crop == "WHEAT":
                    is_ready = (age >= 4 or yield_u >= 3 or day >= 29) and yield_u > 0
                else:
                    is_ready = (age >= 3 or yield_u >= 3 or day >= 29) and yield_u > 0

                if not watered:
                    act = ["WATER"]
                elif is_ready:
                    act = ["HARVEST"]
        elif curr_t is None and curr_t != "LOCKED" and can_plant_now:
            if tomato_seeds > 0:
                act = ["PLANT", "TOMATO"]
                tomato_seeds -= 1
            elif strawberry_seeds > 0:
                act = ["PLANT", "STRAWBERRY"]
                strawberry_seeds -= 1
            elif melon_seeds > 0:
                act = ["PLANT", "MELON"]
                melon_seeds -= 1
            elif carrot_seeds > 0:
                act = ["PLANT", "CARROT"]
                carrot_seeds -= 1

        if act != ["PASS"]:
            claimed_targets.add(w_pos)
            worker_actions.append(act)
            continue

        # Target best job: Water (1000) > Dig (800) > Harvest (600) > Plant (300)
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
    print("   TESTING 100-TILE EXPANSION CRUSHER ENGINE")
    print("=" * 65)
    env = make("kaggriculture", debug=True)
    steps = env.run([quad_expansion_army_agent, "starter"])
    final = steps[-1]
    r0 = final[0].get("reward", 0)
    r1 = final[1].get("reward", 0)

    print(f"\nFinal Scores:")
    print(f"  P0 (Quad Army Crusher): ${r0:,.2f}")
    print(f"  P1 (Starter Baseline):  ${r1:,.2f}")
    diff = r0 - r1
    print(f"  Advantage: +${diff:,.2f} (+{(diff/r1)*100:.1f}%)")

    obs0 = final[0]["observation"]
    farm0 = obs0["farms"][0]
    unlocked = farm0.get("unlocked_quadrants", [])
    tiles = farm0.get("tiles", [])
    usable = sum(1 for row in tiles for t in row if t != "LOCKED")
    planted = sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get("kind") == "PLANT")
    print(f"  Unlocked Quadrants: {unlocked} ({usable} tiles)")
    print(f"  Planted Crop Tiles: {planted}")

    html = env.render(mode="html")
    with open("web/official_replay.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("[OK] Saved replay HTML to web/official_replay.html")

if __name__ == "__main__":
    run_test()

"""
test_100_tile_mega_farm.py — Full 100-Tile Multi-Quadrant Expansion & Dense Workforce Mega-Farm.
Unlocks all quadrants, fills 100% of tiles with crops & animals, hires maximum helping hands.
"""

import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import warnings
warnings.filterwarnings("ignore")

import kaggle_environments
from kaggle_environments import make

# Diamond pasture layout right around the shed
PASTURE_COORDS = [
    (4, 0),
    (3, 1), (4, 1),
    (3, 2), (4, 2), (5, 2),
    (3, 3), (4, 3)
]

def mega_farm_agent(obs, config=None):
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
    # 1. CONTINUOUS LIQUIDATION (Zero-Shed Overflow, Maximum Cash)
    # -------------------------------------------------------------
    for item, qty in list(shed.items()):
        if qty > 0 and item not in ["FERTILIZER", "GOOSE", "COW", "SHEEP"]:
            if item == "WHEAT" and day < 28:
                sell_amt = max(0, qty - 10) # Keep small reserve for animal feed
            elif day >= 28:
                sell_amt = int(qty)
            elif item in ["TOMATO", "STRAWBERRY", "MILK", "WOOL"]:
                sell_amt = min(int(qty), 25)
            elif item == "MELON":
                sell_amt = min(int(qty), 25)
            else: # CARROT
                sell_amt = min(int(qty), 40)

            if sell_amt > 0:
                market_actions.append(["SELL", item, int(sell_amt)])

    # -------------------------------------------------------------
    # 2. PROGRESSIVE MULTI-QUADRANT EXPANSION (NW -> NE -> SW -> SE)
    # -------------------------------------------------------------
    num_quads = len(unlocked)
    if "NE" not in unlocked and money >= 1200 and day <= 10:
        market_actions.append(["BUY_LAND"])
        money -= 1000
    elif "SW" not in unlocked and "NE" in unlocked and money >= 2300 and day <= 16:
        market_actions.append(["BUY_LAND"])
        money -= 2000
    elif "SE" not in unlocked and "SW" in unlocked and money >= 4500 and day <= 20:
        market_actions.append(["BUY_LAND"])
        money -= 4000

    # -------------------------------------------------------------
    # 3. GET ACCESSIBLE TILES
    # -------------------------------------------------------------
    usable_coords = [(x, y) for y in range(len(tiles)) for x in range(len(tiles[y])) if tiles[y][x] != "LOCKED"]
    total_usable = len(usable_coords)

    # -------------------------------------------------------------
    # 4. SCALE LARGE HELPING HANDS WORKFORCE
    # 1 quad (25 tiles): 6 workers | 2 quads (50 tiles): 9 workers | 3-4 quads (75-100 tiles): 12-14 workers
    # -------------------------------------------------------------
    if day <= 26:
        if num_quads == 1:
            target_hires = 5
        elif num_quads == 2:
            target_hires = 8
        elif num_quads == 3:
            target_hires = 11
        else:
            target_hires = 13
    elif day == 27:
        target_hires = 6
    elif day == 28:
        target_hires = 3
    else:
        target_hires = 0

    fibs = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233]
    if hires_today < target_hires and hires_today < len(fibs):
        hire_cost = fibs[hires_today]
        if money >= hire_cost + 40:
            market_actions.append(["HIRE"])
            money -= hire_cost

    # -------------------------------------------------------------
    # 5. LIVESTOCK (Cows + Sheep) PROCUREMENT
    # -------------------------------------------------------------
    cow_in_shed = shed.get("COW", 0)
    sheep_in_shed = shed.get("SHEEP", 0)
    empty_pastures = sum(1 for (x, y) in usable_coords if isinstance(tiles[y][x], dict) and tiles[y][x].get("kind") == "PASTURE" and tiles[y][x].get("animal") is None)
    active_animals = sum(1 for (x, y) in usable_coords if isinstance(tiles[y][x], dict) and tiles[y][x].get("kind") == "PASTURE" and tiles[y][x].get("animal") is not None)

    if empty_pastures > 0 and (cow_in_shed + sheep_in_shed) == 0 and day <= 15:
        if active_animals % 2 == 0 and money >= 450:
            market_actions.append(["BUY_ANIMAL", "COW", 1])
            money -= 400
            cow_in_shed += 1
        elif money >= 300:
            market_actions.append(["BUY_ANIMAL", "SHEEP", 1])
            money -= 250
            sheep_in_shed += 1

    # -------------------------------------------------------------
    # 6. DENSE FULL-FARM CROP SOWING (Zero Empty Tiles Allowed!)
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
        # 1. Ongoing Tomatoes (Up to 10 on Day 0-5)
        if day <= 5 and (planted_tomatoes + tomato_seeds) < 10 and money >= 80 and empty_spots > 2:
            buy_t = min(10 - planted_tomatoes - tomato_seeds, empty_spots, int(money // 40))
            if buy_t > 0:
                market_actions.append(["BUY_SEED", "TOMATO", buy_t])
                money -= buy_t * 40
                tomato_seeds += buy_t
                empty_spots -= buy_t

        # 2. Ongoing Strawberries (Up to 8 on Day 0-5)
        if day <= 5 and (planted_strawberries + strawberry_seeds) < 8 and money >= 120 and empty_spots > 2:
            buy_s = min(8 - planted_strawberries - strawberry_seeds, empty_spots, int(money // 60))
            if buy_s > 0:
                market_actions.append(["BUY_SEED", "STRAWBERRY", buy_s])
                money -= buy_s * 60
                strawberry_seeds += buy_s
                empty_spots -= buy_s

        # 3. Wheat for animal feed & grain profit (Up to 8)
        if day <= 8 and (planted_wheat + wheat_seeds) < 8 and money >= 60 and empty_spots > 2:
            buy_w = min(8 - planted_wheat - wheat_seeds, empty_spots, int(money // 10))
            if buy_w > 0:
                market_actions.append(["BUY_SEED", "WHEAT", buy_w])
                money -= buy_w * 10
                wheat_seeds += buy_w
                empty_spots -= buy_w

        # 4. Melons for explosive revenue (Up to 12 early, up to 20 post-expansion)
        target_m = 10 if day <= 6 else (18 if 12 <= day <= 17 else 0)
        if target_m > 0 and (planted_melons + melon_seeds) < target_m and money >= 240 and empty_spots > 3:
            buy_m = min(target_m - planted_melons - melon_seeds, empty_spots, int(money // 80))
            if buy_m > 0:
                market_actions.append(["BUY_SEED", "MELON", buy_m])
                money -= buy_m * 80
                melon_seeds += buy_m
                empty_spots -= buy_m

        # 5. Rapid-Cycling Carrots (Fill 100% of all remaining empty tiles!)
        total_seeds_held = carrot_seeds + tomato_seeds + strawberry_seeds + wheat_seeds + melon_seeds
        needed_c = max(0, empty_spots - total_seeds_held)
        if needed_c > 0 and money >= 20:
            buy_c = min(needed_c, int(money // 20))
            if buy_c > 0:
                market_actions.append(["BUY_SEED", "CARROT", buy_c])
                money -= buy_c * 20

    # -------------------------------------------------------------
    # 7. ZERO-REST WORKER DISPATCHER
    # Pastures / Animals -> Water -> Dig -> Harvest -> Plant -> Patrol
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

    animal_jobs = []
    water_jobs = []
    harvest_jobs = []
    dig_jobs = []
    plant_jobs = []

    for (x, y) in usable_coords:
        t = tiles[y][x]
        if isinstance(t, dict):
            kind = t.get("kind")
            if kind == "PASTURE":
                animal = t.get("animal")
                if animal in ["COW", "SHEEP"]:
                    fed = t.get("fed_today", False)
                    cared = t.get("cared_today", False)
                    yield_u = t.get("yield_units", 0)
                    if yield_u > 0 or not fed or not cared:
                        animal_jobs.append((x, y))
            elif kind == "PLANT":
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
        elif t is None and can_plant_now and (carrot_seeds > 0 or tomato_seeds > 0 or strawberry_seeds > 0 or wheat_seeds > 0 or melon_seeds > 0):
            plant_jobs.append((x, y))

    for w_pos in all_workers:
        wx, wy = w_pos
        curr_t = tiles[wy][wx] if 0 <= wy < 10 and 0 <= wx < 10 else None
        act = ["PASS"]

        if isinstance(curr_t, dict):
            kind = curr_t.get("kind")
            if kind == "WEED":
                act = ["DIG"]
            elif kind == "PASTURE":
                animal = curr_t.get("animal")
                if animal in ["COW", "SHEEP"]:
                    fed = curr_t.get("fed_today", False)
                    cared = curr_t.get("cared_today", False)
                    yield_u = curr_t.get("yield_units", 0)
                    if yield_u > 0:
                        act = ["HARVEST"]
                    elif not fed and shed.get("WHEAT", 0) > 0:
                        act = ["FEED"]
                    elif not cared:
                        act = ["CARE"]
                elif animal is None:
                    if cow_in_shed > 0 or shed.get("COW", 0) > 0:
                        act = ["PLACE", "COW", 1]
                    elif sheep_in_shed > 0 or shed.get("SHEEP", 0) > 0:
                        act = ["PLACE", "SHEEP", 1]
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
        elif curr_t is None and curr_t != "LOCKED":
            if (wx, wy) in PASTURE_COORDS and day >= 2 and day <= 10:
                act = ["BUILD_PASTURE"]
            elif can_plant_now:
                if tomato_seeds > 0:
                    act = ["PLANT", "TOMATO"]
                    tomato_seeds -= 1
                elif strawberry_seeds > 0:
                    act = ["PLANT", "STRAWBERRY"]
                    strawberry_seeds -= 1
                elif wheat_seeds > 0:
                    act = ["PLANT", "WHEAT"]
                    wheat_seeds -= 1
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

        best_target = None
        best_score = -float('inf')

        for t_pos in animal_jobs:
            if t_pos not in claimed_targets:
                s = 1200 - dist(w_pos, t_pos) * 10
                if s > best_score:
                    best_score = s
                    best_target = t_pos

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
    print("   TESTING 100-TILE MEGA-FARM EXPANSION ENGINE")
    print("=" * 65)
    env = make("kaggriculture", debug=True)
    steps = env.run([mega_farm_agent, "starter"])
    final = steps[-1]
    r0 = final[0].get("reward", 0)
    r1 = final[1].get("reward", 0)

    print(f"\nFinal Scores:")
    print(f"  P0 (100-Tile Mega Farm): ${r0:,.2f}")
    print(f"  P1 (Starter Baseline):   ${r1:,.2f}")
    diff = r0 - r1
    print(f"  Advantage: +${diff:,.2f} (+{(diff/r1)*100:.1f}%)")

    # Quadrant and farm stats
    obs0 = final[0]["observation"]
    farm0 = obs0["farms"][0]
    unlocked = farm0.get("unlocked_quadrants", [])
    tiles = farm0.get("tiles", [])
    usable = sum(1 for row in tiles for t in row if t != "LOCKED")
    planted = sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get("kind") == "PLANT")
    pastures = sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get("kind") == "PASTURE")
    print(f"  Unlocked Quadrants: {unlocked} ({usable} tiles)")
    print(f"  Active Planted Tiles: {planted} | Pasture Tiles: {pastures}")

    html = env.render(mode="html")
    with open("web/official_replay.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("[OK] Saved replay HTML to web/official_replay.html")

if __name__ == "__main__":
    run_test()

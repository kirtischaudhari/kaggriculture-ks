"""
test_ultimate_grandmaster.py — The Ultimate Ongoing Crop + Multi-Harvest Arbitrage Engine.
Harvests high-value Tomatoes ($356) and Strawberries ($304) every single day from Day 8 to Day 30.
"""

import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import warnings
warnings.filterwarnings("ignore")

import kaggle_environments
from kaggle_environments import make

def ultimate_grandmaster_agent(obs, config=None):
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
    # 1. SMART ADAPTIVE SHED LIQUIDATION (Capitalize on $300+ Prices!)
    # -------------------------------------------------------------
    for item, qty in list(shed.items()):
        if qty > 0 and item not in ["FERTILIZER", "GOOSE", "COW", "SHEEP"]:
            p = prices.get(item, 50)
            if day >= 28:
                sell_amt = int(qty)
            elif item in ["TOMATO", "STRAWBERRY"]:
                # High-value ongoing crops: sell in steady batches to avoid crashing price
                sell_amt = min(int(qty), 20)
            elif item == "MELON":
                sell_amt = min(int(qty), 20)
            else: # CARROT / WHEAT
                sell_amt = min(int(qty), 35)

            if sell_amt > 0:
                market_actions.append(["SELL", item, sell_amt])

    # -------------------------------------------------------------
    # 2. QUADRANT EXPANSION (NE on Day 3-10)
    # -------------------------------------------------------------
    if "NE" not in unlocked and money >= 1200 and 3 <= day <= 10:
        market_actions.append(["BUY_LAND"])
        money -= 1000

    # -------------------------------------------------------------
    # 3. GET ACCESSIBLE TILES
    # -------------------------------------------------------------
    usable_coords = [(x, y) for y in range(len(tiles)) for x in range(len(tiles[y])) if tiles[y][x] != "LOCKED"]
    num_quads = len(unlocked)

    # -------------------------------------------------------------
    # 4. HIRE DEDICATED WATERING & HARVESTING WORKFORCE
    # -------------------------------------------------------------
    if day <= 26:
        target_hires = 5 if num_quads == 1 else 8
    elif day == 27:
        target_hires = 4
    elif day == 28:
        target_hires = 2
    else:
        target_hires = 0

    fibs = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]
    if hires_today < target_hires and hires_today < len(fibs):
        hire_cost = fibs[hires_today]
        if money >= hire_cost + 40:
            market_actions.append(["HIRE"])
            money -= hire_cost

    # -------------------------------------------------------------
    # 5. STRATEGIC ONGOING + FAST CROP PROCUREMENT
    # Day 0-4: Sows Tomatoes (8) + Strawberries (6) + Melons (6) + Carrots
    # Day 8-30: Ongoing crops harvest EVERY DAY generating huge revenue!
    # -------------------------------------------------------------
    carrot_seeds = seeds.get("CARROT", 0)
    tomato_seeds = seeds.get("TOMATO", 0)
    strawberry_seeds = seeds.get("STRAWBERRY", 0)
    melon_seeds = seeds.get("MELON", 0)

    planted_tomatoes = sum(1 for (x, y) in usable_coords if isinstance(tiles[y][x], dict) and tiles[y][x].get("crop") == "TOMATO")
    planted_strawberries = sum(1 for (x, y) in usable_coords if isinstance(tiles[y][x], dict) and tiles[y][x].get("crop") == "STRAWBERRY")
    planted_melons = sum(1 for (x, y) in usable_coords if isinstance(tiles[y][x], dict) and tiles[y][x].get("crop") == "MELON")
    empty_spots = sum(1 for (x, y) in usable_coords if tiles[y][x] is None)

    can_plant_now = (hour <= 18 and day <= 26)

    if can_plant_now:
        # Step A: Ongoing Tomatoes (8 tiles on Day 0-4) -> yields fruit daily from Day 8 to 30!
        if day <= 4 and (planted_tomatoes + tomato_seeds) < 8 and money >= 80 and empty_spots > 2:
            buy_t = min(8 - planted_tomatoes - tomato_seeds, empty_spots, int(money // 40))
            if buy_t > 0:
                market_actions.append(["BUY_SEED", "TOMATO", buy_t])
                money -= buy_t * 40
                tomato_seeds += buy_t
                empty_spots -= buy_t

        # Step B: Ongoing Strawberries (6 tiles on Day 0-4) -> yields fruit daily from Day 7 to 30!
        if day <= 4 and (planted_strawberries + strawberry_seeds) < 6 and money >= 120 and empty_spots > 2:
            buy_s = min(6 - planted_strawberries - strawberry_seeds, empty_spots, int(money // 60))
            if buy_s > 0:
                market_actions.append(["BUY_SEED", "STRAWBERRY", buy_s])
                money -= buy_s * 60
                strawberry_seeds += buy_s
                empty_spots -= buy_s

        # Step C: Melons (6 on Day 0-6, up to 10 on Day 12-16)
        target_m = 6 if day <= 6 else (10 if 12 <= day <= 16 else 0)
        if target_m > 0 and (planted_melons + melon_seeds) < target_m and money >= 240 and empty_spots > 3:
            buy_m = min(target_m - planted_melons - melon_seeds, empty_spots, int(money // 80))
            if buy_m > 0:
                market_actions.append(["BUY_SEED", "MELON", buy_m])
                money -= buy_m * 80
                melon_seeds += buy_m
                empty_spots -= buy_m

        # Step D: Fast Carrots (Fill all remaining tillable tiles for rapid liquidity)
        total_seeds_held = carrot_seeds + tomato_seeds + strawberry_seeds + melon_seeds
        needed_c = max(0, empty_spots - total_seeds_held)
        if needed_c > 0 and money >= 20:
            buy_c = min(needed_c, int(money // 20))
            if buy_c > 0:
                market_actions.append(["BUY_SEED", "CARROT", buy_c])
                money -= buy_c * 20

    # -------------------------------------------------------------
    # 6. ZERO-REST WORKER DISPATCHER
    # Absolute Priority: Water (1000) > Dig (800) > Harvest (600) > Plant (300)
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
                    # Ongoing crops: ready to harvest whenever yield_units >= 1!
                    is_ready = (yield_u >= 1)
                elif crop == "MELON":
                    is_ready = (age >= 10 or yield_u >= 3 or day >= 29) and yield_u > 0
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

        # In-place immediate action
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
    print("   TESTING ULTIMATE ONGOING GRANDMASTER AGENT")
    print("=" * 65)
    env = make("kaggriculture", debug=True)
    steps = env.run([ultimate_grandmaster_agent, "starter"])
    final = steps[-1]
    r0 = final[0].get("reward", 0)
    r1 = final[1].get("reward", 0)

    print(f"\nFinal Results:")
    print(f"  P0 (Ultimate Ongoing Grandmaster): ${r0:,.2f}")
    print(f"  P1 (Starter Baseline):             ${r1:,.2f}")
    diff = r0 - r1
    print(f"  Advantage: +${diff:,.2f} (+{(diff/r1)*100:.1f}%)")

if __name__ == "__main__":
    run_test()

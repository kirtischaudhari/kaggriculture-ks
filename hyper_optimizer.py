"""
hyper_optimizer.py — Grid Search & Evolutionary Hyperparameter Optimizer for Maximum Profit.
"""

import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import warnings
warnings.filterwarnings("ignore")

import kaggle_environments
from kaggle_environments import make

def make_agent(params):
    melon_target_day0 = params.get("melon_day0", 8)
    melon_target_day12 = params.get("melon_day12", 12)
    tomato_target = params.get("tomato_target", 12)
    ne_money_req = params.get("ne_money", 1200)
    sw_money_req = params.get("sw_money", 3000)
    max_hands_1q = params.get("hands_1q", 3)
    max_hands_2q = params.get("hands_2q", 6)
    max_hands_3q = params.get("hands_3q", 8)
    sell_stagger = params.get("sell_stagger", 20)

    def agent(obs, config=None):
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

        market_actions = []

        # 1. LIQUIDATION
        for item, qty in list(shed.items()):
            if qty > 0 and item not in ["FERTILIZER", "GOOSE", "COW", "SHEEP"]:
                sell_amt = min(int(qty), sell_stagger if day < 29 else int(qty))
                market_actions.append(["SELL", item, sell_amt])

        # 2. LAND EXPANSION
        if "NE" not in unlocked and money >= ne_money_req and 3 <= day <= 10:
            market_actions.append(["BUY_LAND"])
            money -= 1000
        elif "NE" in unlocked and "SW" not in unlocked and money >= sw_money_req and 6 <= day <= 12 and sw_money_req > 0:
            market_actions.append(["BUY_LAND"])
            money -= 2000

        # 3. GET ACCESSIBLE TILES
        usable_coords = [(x, y) for y in range(len(tiles)) for x in range(len(tiles[y])) if tiles[y][x] != "LOCKED"]
        num_quads = len(unlocked)

        # 4. HIRE HANDS
        if day <= 26:
            target_hires = max_hands_1q if num_quads == 1 else (max_hands_2q if num_quads == 2 else max_hands_3q)
        elif day == 27:
            target_hires = min(num_quads * 2, 4)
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

        # 5. DIVERSIFIED SEED PROCUREMENT
        carrot_seeds = seeds.get("CARROT", 0)
        tomato_seeds = seeds.get("TOMATO", 0)
        melon_seeds = seeds.get("MELON", 0)

        planted_tomatoes = sum(1 for (x, y) in usable_coords if isinstance(tiles[y][x], dict) and tiles[y][x].get("crop") == "TOMATO")
        planted_melons = sum(1 for (x, y) in usable_coords if isinstance(tiles[y][x], dict) and tiles[y][x].get("crop") == "MELON")

        empty_spots = sum(1 for (x, y) in usable_coords if tiles[y][x] is None)
        can_plant_now = (hour <= 18 and day <= 26)

        if can_plant_now:
            # Melons
            target_m = melon_target_day0 if day <= 6 else (melon_target_day12 if 12 <= day <= 16 else 0)
            if target_m > 0 and (planted_melons + melon_seeds) < target_m and money >= 240 and empty_spots > 4:
                buy_m = min(target_m - planted_melons - melon_seeds, empty_spots, int(money // 80))
                if buy_m > 0:
                    market_actions.append(["BUY_SEED", "MELON", buy_m])
                    money -= buy_m * 80
                    melon_seeds += buy_m

            # Ongoing Tomatoes
            if day <= 8 and (planted_tomatoes + tomato_seeds) < tomato_target and money >= 150 and empty_spots > 4:
                buy_t = min(tomato_target - planted_tomatoes - tomato_seeds, empty_spots, int(money // 50))
                if buy_t > 0:
                    market_actions.append(["BUY_SEED", "TOMATO", buy_t])
                    money -= buy_t * 50
                    tomato_seeds += buy_t

            # Carrots
            needed_c = max(0, empty_spots - carrot_seeds - tomato_seeds - melon_seeds)
            if needed_c > 0 and money >= 20:
                buy_c = min(needed_c, int(money // 20))
                if buy_c > 0:
                    market_actions.append(["BUY_SEED", "CARROT", buy_c])
                    money -= buy_c * 20
                    carrot_seeds += buy_c

        # 6. WORKER DISPATCH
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
                    max_d = 12 if crop == "MELON" else (11 if crop == "TOMATO" else 3)

                    is_ready = False
                    if crop in ["CARROT", "WHEAT", "MELON"]:
                        if (age >= max_d or yield_u >= 3 or day >= 29) and yield_u > 0:
                            is_ready = True
                    elif crop == "TOMATO":
                        if yield_u > 0:
                            is_ready = True

                    if not watered:
                        water_jobs.append((x, y))
                    elif is_ready:
                        harvest_jobs.append((x, y))
                elif kind == "WEED":
                    dig_jobs.append((x, y))
            elif t is None and can_plant_now and (carrot_seeds > 0 or tomato_seeds > 0 or melon_seeds > 0):
                plant_jobs.append((x, y))

        for w_idx, w_pos in enumerate(all_workers):
            wx, wy = w_pos
            curr_t = tiles[wy][wx] if 0 <= wy < 10 and 0 <= wx < 10 else None
            act = ["PASS"]

            if isinstance(curr_t, dict):
                kind = curr_t.get("kind")
                if kind == "WEED":
                    act = ["DIG"]
                elif kind == "PLANT":
                    crop = curr_t.get("crop", "CARROT")
                    age = day - curr_t.get("planted_day", 0)
                    yield_u = curr_t.get("yield_units", 0)
                    watered = curr_t.get("watered_today", False)
                    max_d = 12 if crop == "MELON" else (11 if crop == "TOMATO" else 3)
                    is_ready = (age >= max_d or yield_u >= 3 or day >= 29) if crop in ["CARROT", "WHEAT", "MELON"] else (yield_u > 0)

                    if not watered:
                        act = ["WATER"]
                    elif is_ready and yield_u > 0:
                        act = ["HARVEST"]
            elif curr_t is None and curr_t != "LOCKED" and can_plant_now:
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
        return {"farmer": farmer_act, "hands": hands_act, "market": market_actions[:10]}

    return agent


def optimize():
    print("=" * 65)
    print("   AUTOMATED HYPERPARAMETER PROFIT MAXIMIZER")
    print("=" * 65)

    candidates = [
        {"name": "Config A: Pure Melon-Carrot Snowball", "melon_day0": 8, "melon_day12": 12, "tomato_target": 0, "ne_money": 1100, "sw_money": 0, "hands_1q": 3, "hands_2q": 6, "hands_3q": 8, "sell_stagger": 25},
        {"name": "Config B: Tomato Arbitrage + Melons", "melon_day0": 6, "melon_day12": 0, "tomato_target": 18, "ne_money": 1200, "sw_money": 0, "hands_1q": 3, "hands_2q": 6, "hands_3q": 8, "sell_stagger": 20},
        {"name": "Config C: Heavy Melon Sprints (12 Melons)", "melon_day0": 12, "melon_day12": 16, "tomato_target": 0, "ne_money": 1200, "sw_money": 0, "hands_1q": 4, "hands_2q": 7, "hands_3q": 9, "sell_stagger": 30},
        {"name": "Config D: Rapid 50-Tile Carrot-Melon Engine", "melon_day0": 6, "melon_day12": 8, "tomato_target": 0, "ne_money": 1000, "sw_money": 0, "hands_1q": 3, "hands_2q": 6, "hands_3q": 8, "sell_stagger": 100},
    ]

    best_score = -1
    best_config = None

    env = make("kaggriculture", debug=True)

    for cand in candidates:
        ag = make_agent(cand)
        steps = env.run([ag, "starter"])
        r0 = steps[-1][0]["reward"]
        r1 = steps[-1][1]["reward"]
        print(f"[{cand['name']}] -> P0: ${r0:,.2f} | Baseline P1: ${r1:,.2f} | Edge: +${r0-r1:,.2f}")
        if r0 > best_score:
            best_score = r0
            best_config = cand

    print("\n" + "=" * 65)
    print(f"🏆 BEST POLICY: {best_config['name']}")
    print(f"🏆 MAXIMUM REWARD ACHIEVED: ${best_score:,.2f}")
    print("=" * 65)

if __name__ == "__main__":
    optimize()

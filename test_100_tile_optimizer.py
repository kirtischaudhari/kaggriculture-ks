"""
test_100_tile_optimizer.py — 100-Tile Full Farm Expansion & Maximum Profit Engine.
"""

import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import warnings
warnings.filterwarnings("ignore")

import kaggle_environments
from kaggle_environments import make

def full_100_tile_optimizer(obs, config=None):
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
    unlocked = farm.get("unlocked_quadrants", ["NW"])
    hires_today = farm.get("hires_today", 0)
    shed = priv.get("shed", {})
    seeds = priv.get("seeds", {})

    market_actions = []

    # -------------------------------------------------------------
    # 1. IMMEDIATE LIQUIDATION FROM SHED
    # -------------------------------------------------------------
    for item, qty in list(shed.items()):
        if qty > 0 and item not in ["FERTILIZER", "GOOSE", "COW", "SHEEP"]:
            market_actions.append(["SELL", item, int(qty)])

    # -------------------------------------------------------------
    # 2. RAPID 4-QUADRANT EXPANSION (NW -> NE -> SW -> SE)
    # Unlock all 100 tiles as soon as financial milestones are met
    # -------------------------------------------------------------
    if "NE" not in unlocked and money >= 1600 and day >= 3:
        market_actions.append(["BUY_LAND"])
        money -= 1000
    elif "NE" in unlocked and "SW" not in unlocked and money >= 2800 and day >= 6:
        market_actions.append(["BUY_LAND"])
        money -= 2000
    elif "SW" in unlocked and "SE" not in unlocked and money >= 5000 and day >= 9:
        market_actions.append(["BUY_LAND"])
        money -= 4000

    # -------------------------------------------------------------
    # 3. GET ALL ACCESSIBLE UNLOCKED TILES
    # -------------------------------------------------------------
    usable_coords = []
    for y in range(len(tiles)):
        for x in range(len(tiles[y])):
            if tiles[y][x] != "LOCKED":
                usable_coords.append((x, y))

    num_quads = len(unlocked)

    # -------------------------------------------------------------
    # 4. WORKER HIRING: Scale hands with unlocked quadrants
    # 1 Quad  (25 tiles)  -> 3 hands (4 workers = 96 actions/day)
    # 2 Quads (50 tiles)  -> 6 hands (7 workers = 168 actions/day)
    # 3 Quads (75 tiles)  -> 8 hands (9 workers = 216 actions/day)
    # 4 Quads (100 tiles) -> 10 hands (11 workers = 264 actions/day)
    # -------------------------------------------------------------
    if day <= 26:
        target_hires = 3 if num_quads == 1 else (6 if num_quads == 2 else (8 if num_quads == 3 else 10))
    elif day == 27:
        target_hires = min(num_quads * 2, 6)
    elif day == 28:
        target_hires = min(num_quads, 3)
    else:
        target_hires = 0  # Final days: conserve cash

    fibs = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89]
    if hires_today < target_hires and hires_today < len(fibs):
        hire_cost = fibs[hires_today]
        if money >= hire_cost + 60:
            market_actions.append(["HIRE"])
            money -= hire_cost

    # -------------------------------------------------------------
    # 5. BULK SEED PURCHASING (No artificial batch cap!)
    # -------------------------------------------------------------
    carrot_seeds = seeds.get("CARROT", 0)
    empty_spots = sum(1 for (x, y) in usable_coords if tiles[y][x] is None)

    if day <= 26:
        needed = max(0, empty_spots - carrot_seeds)
        if needed > 0 and money >= 20:
            # Buy as many as needed up to available cash
            buy_amt = min(needed, int(money // 20))
            if buy_amt > 0:
                market_actions.append(["BUY_SEED", "CARROT", buy_amt])
                money -= buy_amt * 20
                carrot_seeds += buy_amt

    # -------------------------------------------------------------
    # 6. DISPATCH WORKERS (FARMER + HANDS)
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
    harvest_jobs = []
    water_jobs = []
    plant_jobs = []
    weed_jobs = []

    for (x, y) in usable_coords:
        t = tiles[y][x]
        if isinstance(t, dict):
            kind = t.get("kind")
            if kind == "PLANT":
                age = day - t.get("planted_day", 0)
                crop = t.get("crop", "CARROT")
                max_d = 3 if crop == "CARROT" else 4
                yield_u = t.get("yield_units", 0)
                if (age >= max_d or yield_u >= 3 or day >= 29) and yield_u > 0:
                    harvest_jobs.append((x, y))
                elif not t.get("watered_today", False):
                    water_jobs.append((x, y))
            elif kind == "WEED":
                weed_jobs.append((x, y))
        elif t is None and carrot_seeds > 0 and day <= 26:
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
                age = day - curr_t.get("planted_day", 0)
                max_d = 3 if curr_t.get("crop") == "CARROT" else 4
                yield_u = curr_t.get("yield_units", 0)
                if (age >= max_d or yield_u >= 3 or day >= 29) and yield_u > 0:
                    act = ["HARVEST"]
                elif not curr_t.get("watered_today", False):
                    act = ["WATER"]
        elif curr_t is None and curr_t != "LOCKED" and carrot_seeds > 0 and day <= 26:
            act = ["PLANT", "CARROT"]
            carrot_seeds -= 1

        if act != ["PASS"]:
            claimed_targets.add(w_pos)
            worker_actions.append(act)
            continue

        # Choose closest job
        best_target = None
        best_score = -float('inf')

        # Prioritize Harvest (600) > Water (450) > Plant (250) > Weed (100)
        for t_pos in harvest_jobs:
            if t_pos not in claimed_targets:
                s = 600 - dist(w_pos, t_pos) * 10
                if s > best_score:
                    best_score = s
                    best_target = t_pos

        for t_pos in water_jobs:
            if t_pos not in claimed_targets:
                s = 450 - dist(w_pos, t_pos) * 10
                if s > best_score:
                    best_score = s
                    best_target = t_pos

        for t_pos in plant_jobs:
            if t_pos not in claimed_targets:
                s = 250 - dist(w_pos, t_pos) * 10
                if s > best_score:
                    best_score = s
                    best_target = t_pos

        for t_pos in weed_jobs:
            if t_pos not in claimed_targets:
                s = 100 - dist(w_pos, t_pos) * 10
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
    print("   TESTING 100-TILE FULL EXPANSION OPTIMIZER")
    print("=" * 65)
    env = make("kaggriculture", debug=True)
    steps = env.run([full_100_tile_optimizer, "starter"])
    final = steps[-1]
    r0 = final[0].get("reward", 0)
    r1 = final[1].get("reward", 0)

    print(f"\nFinal Scores:")
    print(f"  P0 (100-Tile Optimizer): ${r0:,.2f}")
    print(f"  P1 (Starter Baseline):   ${r1:,.2f}")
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

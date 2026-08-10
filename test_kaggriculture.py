"""
test_kaggriculture.py — Environment probe and validation script.

Initializes the Kaggriculture environment, inspects its configuration,
observation schema, and runs a short probe game to verify everything works.
"""

import json
import os
import sys
import warnings

# Suppress noisy OpenSpiel stderr warnings that cause PowerShell to report
# false exit code 1. Redirect stderr during import, then restore it.
warnings.filterwarnings("ignore")
_stderr = sys.stderr
sys.stderr = open(os.devnull, "w")
try:
    from kaggle_environments import make
finally:
    sys.stderr.close()
    sys.stderr = _stderr

# Force UTF-8 output on Windows to avoid cp1252 encoding errors
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def inspect_environment():
    print("=" * 60)
    print("1. INITIALIZING ENVIRONMENT & SPECIFICATION")
    print("=" * 60)

    env = make("kaggriculture", debug=True)

    # Configuration parameters
    print("\n--- Environment Configuration ---")
    print(json.dumps(dict(env.configuration), indent=2))

    # Environment Specification (Actions & Observations schemas)
    print("\n--- Action Schema ---")
    spec = env.specification
    print(json.dumps(spec.get("action", {}), indent=2))

    print("\n--- Observation Schema (keys only) ---")
    obs_spec = spec.get("observation", {})
    for key, val in obs_spec.items():
        shared = val.get("shared", "N/A") if isinstance(val, dict) else "N/A"
        desc = val.get("description", "")[:80] if isinstance(val, dict) else ""
        print(f"  {key:30s} shared={str(shared):5s}  {desc}")

    print("\n" + "=" * 60)
    print("2. TESTING RESET & OBSERVATION STRUCTURE")
    print("=" * 60)

    obs_list = env.reset(num_agents=2)
    print(f"\nNumber of agents: {len(obs_list)}")

    # Agent 0 observation overview
    agent_0_obs = obs_list[0].get("observation", {})
    print("\n--- Agent 0 Observation Keys ---")
    for key in agent_0_obs.keys():
        val = agent_0_obs[key]
        type_str = type(val).__name__
        if isinstance(val, (list, dict)):
            summary = f"{type_str} of length {len(val)}"
        else:
            summary = f"{type_str} = {val}"
        print(f"  {key:30s} {summary}")

    # Private state details
    private = agent_0_obs.get("private", {})
    print("\n--- Private State ---")
    print(f"  Shed items:       {list(private.get('shed', {}).keys())}")
    print(f"  Seed types:       {list(private.get('seeds', {}).keys())}")
    print(f"  Inventories:      {len(private.get('inventories', []))} (farmer + hands)")

    # Farm state details
    farms = agent_0_obs.get("farms", [])
    if farms:
        farm = farms[0]
        print("\n--- Player 0 Farm ---")
        print(f"  Money:            ${farm['money']:.0f}")
        print(f"  Farmer position:  {farm['farmer']}")
        print(f"  Hands:            {len(farm['hands'])}")
        print(f"  Unlocked quads:   {farm['unlocked_quadrants']}")
        print(f"  Grid size:        {len(farm['tiles'])}x{len(farm['tiles'][0])}")

        # Tile summary
        locked = sum(1 for row in farm["tiles"] for t in row if t == "LOCKED")
        empty = sum(1 for row in farm["tiles"] for t in row if t is None)
        print(f"  Empty tiles:      {empty}")
        print(f"  Locked tiles:     {locked}")

    # Market state
    market = agent_0_obs.get("market", {})
    print("\n--- Market ---")
    print(f"  Products:  {list(market.get('prices', {}).keys())}")
    print(f"  Prices:    {market.get('prices', {})}")

    print("\n" + "=" * 60)
    print("3. RUNNING PROBE GAME (full 720 steps)")
    print("=" * 60)

    # A simple agent that actually does something useful:
    # buys carrot seeds, plants, waters, harvests, and sells.
    def probe_agent(obs, config):
        player = obs.get("player", 0)
        farms_list = obs.get("farms", [])
        priv = obs.get("private", {}) or {}
        day = obs.get("day", 0)

        if not farms_list or player >= len(farms_list):
            return {"farmer": ["PASS"], "hands": [], "market": []}

        farm = farms_list[player]
        fx, fy = farm["farmer"]
        tile = farm["tiles"][fy][fx]
        shed = priv.get("shed", {})
        seeds = priv.get("seeds", {})
        money = farm["money"]

        farmer_action = ["PASS"]
        market_actions = []

        # Sell any carrots in shed
        if shed.get("CARROT", 0) > 0:
            market_actions.append(["SELL", "CARROT", shed["CARROT"]])

        # Buy carrot seeds when we have none
        if seeds.get("CARROT", 0) == 0 and money >= 20:
            market_actions.append(["BUY_SEED", "CARROT", 1])

        # Plant, water, or harvest based on tile state
        if tile is None and seeds.get("CARROT", 0) > 0:
            farmer_action = ["PLANT", "CARROT"]
        elif isinstance(tile, dict) and tile.get("kind") == "PLANT":
            crop = tile.get("crop", "")
            age = day - tile.get("planted_day", 0)
            if age >= 3 and tile.get("yield_units", 0) > 0:
                farmer_action = ["HARVEST"]
            elif not tile.get("watered_today", False):
                farmer_action = ["WATER"]
        elif isinstance(tile, dict) and tile.get("kind") == "WEED":
            farmer_action = ["DIG"]

        hands_actions = [["PASS"] for _ in farm.get("hands", [])]

        return {
            "farmer": farmer_action,
            "hands": hands_actions,
            "market": market_actions,
        }

    try:
        steps = env.run([probe_agent, "starter"])
        total_steps = len(steps)
        print(f"\n  Game completed: {total_steps} steps recorded")

        # Final results
        final = steps[-1]
        for i in range(2):
            status = final[i].get("status", "?")
            reward = final[i].get("reward", 0)
            agent_name = "probe_agent" if i == 0 else "starter"
            print(f"  Player {i} ({agent_name}): status={status}, reward=${reward:.0f}")

        # Sample mid-game state
        mid = total_steps // 2
        if mid < total_steps:
            mid_state = steps[mid][0]
            mid_obs = mid_state.get("observation", {})
            mid_farm = mid_obs.get("farms", [{}])[0]
            print(f"\n  --- Mid-game snapshot (step {mid}) ---")
            print(f"  Day {mid_obs.get('day', '?')}, Hour {mid_obs.get('hour', '?')}")
            print(f"  P0 money: ${mid_farm.get('money', 0):.0f}")
            print(f"  Market prices: {mid_obs.get('market', {}).get('prices', {})}")

        # Determine winner
        p0_reward = final[0].get("reward", 0)
        p1_reward = final[1].get("reward", 0)
        print()
        if p0_reward > p1_reward:
            print(f"  [WIN] Player 0 (probe_agent) wins! ${p0_reward:.0f} vs ${p1_reward:.0f}")
        elif p1_reward > p0_reward:
            print(f"  [WIN] Player 1 (starter) wins! ${p1_reward:.0f} vs ${p0_reward:.0f}")
        else:
            print(f"  [TIE] Both players ended with ${p0_reward:.0f}")

    except Exception as e:
        print(f"\n  [ERROR] Error during env.run: {e}")
        import traceback
        traceback.print_exc()
        return 1

    print("\n" + "=" * 60)
    print("[OK] All checks passed!")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(inspect_environment())
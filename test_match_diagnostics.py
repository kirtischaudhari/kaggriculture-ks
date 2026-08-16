"""
test_match_diagnostics.py — Rigorous Validation for Player 0, Player 1, and Self-Play Matchups.
"""

import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import warnings
warnings.filterwarnings("ignore")

import kaggle_environments
from kaggle_environments import make
from submission import my_agent

def run_diagnostics():
    print("=" * 65)
    print("   KAGGRICULTURE MATCH DIAGNOSTICS & AGENT VALIDATION")
    print("=" * 65)
    env = make("kaggriculture", debug=True)

    # Test 1: P0 = my_agent, P1 = starter
    print("\n--- Test 1: my_agent as Player 0 vs Starter ---")
    steps1 = env.run([my_agent, "starter"])
    r0_1 = steps1[-1][0]["reward"]
    r1_1 = steps1[-1][1]["reward"]
    status0_1 = steps1[-1][0]["status"]
    status1_1 = steps1[-1][1]["status"]
    print(f"Outcome: P0={status0_1} (${r0_1:,.2f}) | P1={status1_1} (${r1_1:,.2f})")

    # Test 2: P0 = starter, P1 = my_agent (Testing Player 1 slot!)
    print("\n--- Test 2: my_agent as Player 1 vs Starter ---")
    steps2 = env.run(["starter", my_agent])
    r0_2 = steps2[-1][0]["reward"]
    r1_2 = steps2[-1][1]["reward"]
    status0_2 = steps2[-1][0]["status"]
    status1_2 = steps2[-1][1]["status"]
    print(f"Outcome: P0={status0_2} (${r0_2:,.2f}) | P1={status1_2} (${r1_2:,.2f})")

    # Test 3: Self-Play (my_agent vs my_agent)
    print("\n--- Test 3: Self-Play (my_agent vs my_agent) ---")
    steps3 = env.run([my_agent, my_agent])
    r0_3 = steps3[-1][0]["reward"]
    r1_3 = steps3[-1][1]["reward"]
    status0_3 = steps3[-1][0]["status"]
    status1_3 = steps3[-1][1]["status"]
    print(f"Outcome: P0={status0_3} (${r0_3:,.2f}) | P1={status1_3} (${r1_3:,.2f})")

    # Check for any INVALID actions or errors across all steps
    errors = []
    for step_idx, step in enumerate(steps1 + steps2 + steps3):
        for p_idx in [0, 1]:
            st = step[p_idx].get("status")
            if st in ["ERROR", "INVALID"]:
                errors.append((step_idx, p_idx, step[p_idx]))

    print(f"\nTotal Invalid Action Errors: {len(errors)}")
    if errors:
        for err in errors[:5]:
            print(f"Error at step {err[0]}, player {err[1]}: {err[2]}")
    else:
        print("[SUCCESS] All actions, moves, and market orders are 100% valid with ZERO errors!")

if __name__ == "__main__":
    run_diagnostics()

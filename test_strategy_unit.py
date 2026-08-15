"""
test_strategy_unit.py — Unit test suite for Kaggriculture strategy and math models.
"""

from src.constants import (
    compute_market_price, fibonacci_hire_cost, SHED_TILES, CROPS, ANIMALS
)
from src.pathfinding import (
    manhattan_distance, get_direction_action, find_path_bfs, find_closest_shed_tile
)
from src.strategy import StrategyEngine
from src.agent import my_agent


def test_market_pricing():
    print("Testing market pricing math...")
    # Test baseline
    assert compute_market_price("WHEAT", 10000) == 25.0
    # Test scarcity (inv < 10000, T=400)
    p_wheat_scarcity = compute_market_price("WHEAT", 9600)
    assert abs(p_wheat_scarcity - 45.0) < 0.01, f"Expected 45.0, got {p_wheat_scarcity}"

    # Test carrot glut (inv > 10000, T=450, base=35, target=0.70 -> 35 - 0.7*35 = 10.5)
    p_carrot_glut = compute_market_price("CARROT", 10450)
    assert abs(p_carrot_glut - 10.5) < 0.01, f"Expected 10.5, got {p_carrot_glut}"

    # Test price floor
    p_straw_crash = compute_market_price("STRAWBERRY", 12000)
    assert p_straw_crash >= 1.0, f"Price should be >= 1.0, got {p_straw_crash}"
    print("  [OK] Market pricing formulas 100% verified.")


def test_pathfinding():
    print("Testing grid pathfinding and distance metrics...")
    assert manhattan_distance((0, 0), (4, 4)) == 8
    assert get_direction_action((4, 4), (4, 3)) == "NORTH"
    assert get_direction_action((4, 4), (5, 4)) == "EAST"
    assert get_direction_action((4, 4), (4, 5)) == "SOUTH"
    assert get_direction_action((4, 4), (3, 4)) == "WEST"

    closest = find_closest_shed_tile((0, 0))
    assert closest == (4, 4)

    path = find_path_bfs((0, 0), (2, 0))
    assert len(path) == 2
    assert path == ["EAST", "EAST"]
    print("  [OK] Pathfinding functions verified.")


def test_strategy_engine():
    print("Testing strategy engine decision-making...")
    engine = StrategyEngine(player_id=0)

    mock_obs = {
        "player": 0,
        "day": 1,
        "hour": 0,
        "step": 24,
        "farms": [
            {
                "money": 3000.0,
                "tiles": [[None for _ in range(10)] for _ in range(10)],
                "farmer": [4, 4],
                "hands": [],
                "unlocked_quadrants": ["NW"],
                "hires_today": 0
            },
            {
                "money": 3000.0,
                "tiles": [[None for _ in range(10)] for _ in range(10)],
                "farmer": [4, 4],
                "hands": [],
                "unlocked_quadrants": ["NW"],
                "hires_today": 0
            }
        ],
        "private": {
            "shed": {"CARROT": 10},
            "seeds": {"CARROT": 5, "WHEAT": 0},
            "inventories": [{}]
        },
        "market": {
            "inventory": {"CARROT": 10000},
            "prices": {"CARROT": 35.0}
        },
        "town": {"unlocked_shops": []}
    }

    action_dict = my_agent(mock_obs)
    assert "farmer" in action_dict
    assert "hands" in action_dict
    assert "market" in action_dict

    # Check market actions: should sell the 10 carrots in shed and buy seeds if needed
    market_acts = action_dict["market"]
    assert any(act[0] == "SELL" and act[1] == "CARROT" for act in market_acts)

    # Farmer on (4,4) empty tile with carrot seeds should PLANT CARROT
    farmer_act = action_dict["farmer"]
    assert farmer_act == ["PLANT", "CARROT"]
    print("  [OK] Strategy decisions on mock observations verified.")


if __name__ == "__main__":
    test_market_pricing()
    test_pathfinding()
    test_strategy_engine()
    print("\n[SUCCESS] All unit tests passed!")

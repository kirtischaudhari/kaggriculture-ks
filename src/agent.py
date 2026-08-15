"""
src/agent.py — Main Kaggle competition entry point for Farm Optimizer.
"""

from typing import Dict, Any
from .strategy import StrategyEngine

_engines = {}

def my_agent(obs: Dict[str, Any], config: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Kaggriculture Maximum Profit Farm Optimizer Agent.
    Compatible with kaggle_environments.
    """
    player = obs.get("player", 0)
    if player not in _engines:
        _engines[player] = StrategyEngine(player)

    engine = _engines[player]
    farms = obs.get("farms", [])
    if not farms or player >= len(farms):
        return {"farmer": ["PASS"], "hands": [], "market": []}

    farmer_action, hands_actions = engine.coordinate_workers(obs)
    market_actions = engine.select_market_actions(obs)

    return {
        "farmer": farmer_action,
        "hands": hands_actions,
        "market": market_actions,
    }

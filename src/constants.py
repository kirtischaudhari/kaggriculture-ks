"""
src/constants.py — Game constants, pricing models, quadrant data, and rules.
"""

import math
from typing import Dict, Any

# Grid & Episode Configuration
BOARD_SIZE = 10
QUADRANT_SIZE = 5
EPISODE_STEPS = 720
TURNS_PER_DAY = 24
TOTAL_DAYS = 30
STARTING_MONEY = 3000.0
SHED_CAPACITY = 100
MAX_MARKET_ORDERS_PER_TURN = 10
PRICE_FLOOR = 1.0
MARKET_I0 = 10000

# Shed Intersection Tiles
SHED_TILES = {(4, 4), (5, 4), (4, 5), (5, 5)}

# Quadrant Expansion Order and Costs
QUADRANT_COSTS = {
    "NW": 0.0,     # Start Unlocked
    "NE": 1000.0,  # 1st Expansion
    "SW": 2000.0,  # 2nd Expansion
    "SE": 4000.0   # 3rd Expansion
}

QUADRANT_ORDER = ["NW", "NE", "SW", "SE"]

QUADRANT_BOUNDS = {
    "NW": (0, 0, 4, 4),   # min_x, min_y, max_x, max_y
    "NE": (5, 0, 9, 4),
    "SW": (0, 5, 4, 9),
    "SE": (5, 5, 9, 9)
}

# Crop Specifications
CROPS = {
    "WHEAT": {
        "seed_cost": 10.0,
        "base_price": 25.0,
        "first_yield_day": 2,
        "max_yield_day": 4,
        "max_yield": 6,
        "max_yield_unfertilized": 4,
        "ongoing": False,
        "yield_window_start": 2,
    },
    "CARROT": {
        "seed_cost": 20.0,
        "base_price": 35.0,
        "first_yield_day": 2,
        "max_yield_day": 3,
        "max_yield": 4,
        "max_yield_unfertilized": 3,
        "ongoing": False,
        "yield_window_start": 2,
    },
    "TOMATO": {
        "seed_cost": 50.0,
        "base_price": 60.0,
        "first_yield_day": 8,
        "max_yield_day": 11,
        "max_yield": 4,
        "ongoing": True,
        "interval": 1,
    },
    "STRAWBERRY": {
        "seed_cost": 100.0,
        "base_price": 120.0,
        "first_yield_day": 10,
        "max_yield_day": 16,
        "max_yield": 4,
        "ongoing": True,
        "interval": 2,
    },
    "MELON": {
        "seed_cost": 80.0,
        "base_price": 250.0,
        "first_yield_day": 10,
        "max_yield_day": 12,
        "max_yield": 6,
        "ongoing": False,
        "yield_window_start": 6,
    }
}

# Animal Specifications
ANIMALS = {
    "GOOSE": {
        "cost": 300.0,
        "structure": "COOP",
        "product": "EGG",
        "product_base": 50.0,
        "first_yield_day": 4,
        "interval": 1,
        "max_held": 4,
    },
    "COW": {
        "cost": 400.0,
        "structure": "PASTURE",
        "product": "MILK",
        "product_base": 160.0,
        "first_yield_day": 8,
        "interval": 2,
        "max_held": 6,
    },
    "SHEEP": {
        "cost": 500.0,
        "structure": "PASTURE",
        "product": "WOOL",
        "product_base": 200.0,
        "first_yield_day": 6,
        "interval": 3,
        "max_held": 6,
    }
}

# Market Pricing Formulas & Constants
MARKET_PARAMS = {
    "WHEAT": {
        "base": 25.0, "T": 400,
        "below": ("sqrt", 0.80), "above": ("log", 0.20),
        "P_below": 45.0, "P_above": 20.0
    },
    "CARROT": {
        "base": 35.0, "T": 450,
        "below": ("log", 0.20), "above": ("sqrt", 0.70),
        "P_below": 42.0, "P_above": 10.0
    },
    "TOMATO": {
        "base": 60.0, "T": 200,
        "below": ("linear", 0.40), "above": ("sqrt", 0.60),
        "P_below": 84.0, "P_above": 24.0
    },
    "STRAWBERRY": {
        "base": 120.0, "T": 100,
        "below": ("sqrt", 0.70), "above": ("linear", 1.60),
        "P_below": 204.0, "P_above": 1.0
    },
    "MELON": {
        "base": 250.0, "T": 300,
        "below": ("log", 0.20), "above": ("sq", 3.60),
        "P_below": 300.0, "P_above": 1.0
    },
    "EGG": {
        "base": 50.0, "T": 332,
        "below": ("linear", 0.40), "above": ("log", 0.20),
        "P_below": 70.0, "P_above": 40.0
    },
    "MILK": {
        "base": 160.0, "T": 122,
        "below": ("sqrt", 0.60), "above": ("linear", 1.60),
        "P_below": 256.0, "P_above": 1.0
    },
    "WOOL": {
        "base": 200.0, "T": 105,
        "below": ("log", 0.20), "above": ("sq", 3.20),
        "P_below": 240.0, "P_above": 1.0
    },
    "FERTILIZER": {
        "base": 100.0, "T": 200,
        "below": ("linear", 0.40), "above": ("linear", 0.40),
        "P_below": 140.0, "P_above": 60.0
    }
}


def evaluate_f(func_name: str, x: float) -> float:
    """Evaluate market math function f(x)."""
    if x <= 0:
        return 0.0
    if func_name == "linear":
        return float(x)
    elif func_name == "sq":
        return float(x * x)
    elif func_name == "sqrt":
        return math.sqrt(x)
    elif func_name == "log":
        return math.log(x + 1.0)
    elif func_name == "log10":
        return math.log10(x + 1.0)
    return float(x)


def compute_market_price(resource: str, inventory: int) -> float:
    """Calculate dynamic market price given current market inventory."""
    params = MARKET_PARAMS.get(resource)
    if not params:
        return PRICE_FLOOR

    base = params["base"]
    T = params["T"]
    diff = inventory - MARKET_I0

    if diff == 0:
        return base

    is_below = diff < 0
    func_name, target = params["below"] if is_below else params["above"]
    sign = 1.0 if is_below else -1.0

    f_T = evaluate_f(func_name, T)
    amp = (target * base) / (f_T if f_T > 0 else 1.0)
    f_diff = evaluate_f(func_name, abs(diff))

    price = base + sign * amp * f_diff
    return max(PRICE_FLOOR, price)


def fibonacci_hire_cost(hires_today: int, mult: float = 1.0) -> float:
    """Calculate farm hand hire cost: fib(hires_today) * mult."""
    fibs = [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89]
    idx = min(hires_today, len(fibs) - 1)
    return fibs[idx] * mult

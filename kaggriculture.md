# Kaggriculture — Competition Reference Guide

> **Kaggle Simulation Competition · Deadline: Sep 30, 2026 · 2-player turn-based farming sim**

---

## 1. Game Overview

Two players each manage a **10×10 farm** (four 5×5 quadrants). Over **30 in-game days** (720 turns, 24 turns/day) they plant crops, raise animals, hire workers, expand land, and trade at a dynamic market. **The player with the most money at the end wins.** Unsold inventory does not count.

```
┌─────┬─────┐
│ NW  │ NE  │   NW starts unlocked.
│(start)│     │   Unlock order: NE → SW → SE
├─────┼─────┤   Costs: $1,000 → $2,000 → $4,000
│ SW  │ SE  │
│     │     │   Shed is at the center intersection.
└─────┴─────┘   Shed-access tiles: (4,4), (5,4), (4,5), (5,5)
```

---

## 2. Agent Interface

Your agent function receives `obs` (a dict) and optionally `config`, and returns an action dict:

```python
def my_agent(obs, config):
    return {
        "farmer": ["PASS"],         # single action for the main farmer
        "hands":  [["WATER"], ...], # one action per hired hand
        "market": [["BUY_SEED", "WHEAT", 1], ...]  # up to 10 market orders
    }
```

### Key Observation Fields

| Field | Type | Shared? | Description |
|-------|------|---------|-------------|
| `player` | `int` | No | Your player ID (0 or 1) |
| `day` | `int` | Yes | Current day (0-indexed) |
| `hour` | `int` | Yes | Turn within the day (0-indexed) |
| `step` | `int` | Yes | Global step counter |
| `farms` | `list[dict]` | Yes | Public farm state for both players |
| `market` | `dict` | Yes | `{"inventory": {...}, "prices": {...}}` |
| `town` | `dict` | Yes | `{"unlocked_shops": [...]}` |
| `private` | `dict` | No | Your shed, seeds, and per-worker inventories |

### Private State (`obs["private"]`)

```python
{
    "shed":        {"WHEAT": 0, "CARROT": 0, ..., "GOOSE": 0, "COW": 0, "SHEEP": 0, "FERTILIZER": 0},
    "seeds":       {"WHEAT": 0, "CARROT": 0, "TOMATO": 0, "STRAWBERRY": 0, "MELON": 0},
    "inventories": [{}, ...]  # [0] = main farmer, [1+] = hired hands
}
```

### Farm State (`obs["farms"][player]`)

```python
{
    "money":              3000.0,
    "tiles":              [[tile, ...], ...],  # tiles[y][x]
    "farmer":             [4, 4],              # [x, y] position
    "hands":              [[x, y], ...],       # hired hand positions
    "unlocked_quadrants": ["NW"],
    "hires_today":        0
}
```

### Tile Types

| Value | Meaning |
|-------|---------|
| `None` | Empty, usable tile |
| `"LOCKED"` | Tile in unbought quadrant (passable but not usable) |
| `{"kind": "WEED"}` | Weed — must DIG before reuse |
| `{"kind": "PLANT", "crop": "WHEAT", ...}` | Growing crop |
| `{"kind": "COOP"}` | Empty coop (no animal yet) |
| `{"kind": "COOP", "animal": "GOOSE", ...}` | Occupied coop |
| `{"kind": "PASTURE"}` | Empty pasture |
| `{"kind": "PASTURE", "animal": "COW", ...}` | Occupied pasture |

---

## 3. Crops

| Crop | Seed Cost | Base Price | First Yield | Max Yield Day | Max Yield | Ongoing? | Yield/tile/day |
|------|-----------|-----------|-------------|---------------|-----------|----------|----------------|
| **Wheat** | $10 | $25 | Day 2 | Day 4 | 6 (4 unfertilized) | No | 0.80 |
| **Carrot** | $20 | $35 | Day 2 | Day 3 | 4 (3 unfertilized) | No | 0.75 |
| **Tomato** | $50 | $60 | Day 8 | Day 11 | 4 | Yes (every 1 day) | 0.33 |
| **Strawberry** | $100 | $120 | Day 10 | Day 16 | 4 | Yes (every 2 days) | 0.24 |
| **Melon** | $80 | $250 | Day 10 | Day 12 | 6 | No | 0.55 |

### Crop Lifecycle

1. **PLANT** on empty tile → uses 1 seed, starts with `consecutive_unwatered = 1`
2. **WATER** daily — miss 2 consecutive days → becomes WEED
3. **One-time crops**: Bonus window starts at `ceil(max_yield_day / 2)`. Each watered day in the window adds +1 yield (+2 if fertilized). Harvest clears the tile.
4. **Ongoing crops**: Fixed production every `interval` days starting at `first_yield_day`. Production count capped at `max_yield` total fires, then decay begins.
5. **Decay**: After max lifespan, yield drops by 1 every 2 turns until 0 → becomes WEED.

### Fertilizer

- Apply with **FERTILIZE** (costs 1 fertilizer from inventory)
- Lasts 3 days (current day + 2)
- One-time crops: doubles the per-day bonus (2 instead of 1) during the yield window
- Ongoing crops: doubles scheduled production yield (2 instead of 1) — only on watered days

---

## 4. Animals

| Animal | Cost | Structure | Product | First Yield | Interval | Max Held |
|--------|------|-----------|---------|-------------|----------|----------|
| **Goose** | $300 | COOP | EGG ($50) | Day 4 | 1 day | 4 |
| **Cow** | $400 | PASTURE | MILK ($160) | Day 8 | 2 days | 6 |
| **Sheep** | $500 | PASTURE | WOOL ($200) | Day 6 | 3 days | 6 |

### Animal Lifecycle

1. **BUILD_COOP** or **BUILD_PASTURE** on empty tile
2. **BUY_ANIMAL** from market → goes to shed
3. **PICKUP** animal from shed → farmer inventory
4. **PLACE** animal on matching empty structure
5. **FEED** daily with wheat (miss 2 consecutive days → animal escapes, unrecoverable)
6. **HARVEST** to collect product
7. **COLLECT_FERTILIZER** — 1 fertilizer available at end of each day (does not accumulate)
8. **CARE** — banks a yield bonus (see below)

### Care Mechanic

- If both fed AND cared in a day → `pending_care_bonus += 1`
- On production day, if fed → bonus is added to yield, bank resets
- If unfed on production day → base 1 still produced, but bonus is lost and bank resets

---

## 5. All Actions Reference

### Farmer/Hand Actions (one per worker per turn)

| Action | Args | Description |
|--------|------|-------------|
| `NORTH/SOUTH/EAST/WEST` | — | Move 1 tile. Off-board = no-op. LOCKED tiles are passable. |
| `PASS` | — | Do nothing |
| `PLANT` | `<crop>` | Plant seed on empty tile. Consumes 1 seed. |
| `WATER` | — | Water plant (once/day per plant) |
| `HARVEST` | — | Collect crop/animal product into inventory |
| `FERTILIZE` | — | Apply fertilizer from inventory to plant |
| `FEED` | — | Feed animal 1 wheat from inventory |
| `CARE` | — | Care for animal (once/day, banks yield bonus) |
| `COLLECT_FERTILIZER` | — | Collect 1 fertilizer from animal |
| `BUILD_COOP` | — | Build coop on empty tile |
| `BUILD_PASTURE` | — | Build pasture on empty tile |
| `DIG` | — | Remove plant/weed/empty structure. Cannot remove animal. |
| `PICKUP` | `<item> [n]` | Take items from shed (must be shed-adjacent) |
| `DROP` | — | Dump entire inventory into shed (must be shed-adjacent) |
| `PLACE` | `<item> [n]` | Place animal on structure, or deposit items to shed |

### Market Actions (up to 10 per turn)

| Action | Args | Description |
|--------|------|-------------|
| `BUY_SEED` | `<crop> <n>` | Buy seeds at fixed price |
| `BUY_ANIMAL` | `<animal> <n>` | Buy animal at fixed price → shed |
| `BUY_PRODUCT` | `<item> <n>` | Buy WHEAT or FERTILIZER only → shed |
| `SELL` | `<item> <n>` | Sell from shed at dynamic market price |
| `HIRE` | — | Hire farm hand. Cost: `fib(hires_today)` × farmHandCostMult |
| `BUY_LAND` | — | Unlock next quadrant (NE→SW→SE). Costs $1k, $2k, $4k |

---

## 6. Market Mechanics

### Pricing Model

```
price(inv) = base + sign × amp × f(|inv − I0|)
  sign = +1 if inv < I0   (scarcity → price up)
  sign = −1 if inv > I0   (glut → price down)
  amp  = target × base / f(T)
  f ∈ {linear, sq, sqrt, log, log10}
```

- **I0** = 10,000 (starting inventory for all products)
- **Price floor** = $1
- Selling at $1 does NOT add to market inventory (prevents infinite depression)

### Market Price Table

| Resource | Base | T | Below → | Above → | P(I0−T) | P(I0+T) |
|----------|------|---|---------|---------|---------|---------|
| Wheat | $25 | 400 | sqrt 0.80 | log 0.20 | $45 | $20 |
| Carrot | $35 | 450 | log 0.20 | sqrt 0.70 | $42 | $10 |
| Tomato | $60 | 200 | linear 0.40 | sqrt 0.60 | $84 | $24 |
| Strawberry | $120 | 100 | sqrt 0.70 | linear 1.60 | $204 | $1 |
| Melon | $250 | 300 | log 0.20 | sq 3.60 | $300 | $1 |
| Egg | $50 | 332 | linear 0.40 | log 0.20 | $70 | $40 |
| Milk | $160 | 122 | sqrt 0.60 | linear 1.60 | $256 | $1 |
| Wool | $200 | 105 | log 0.20 | sq 3.20 | $240 | $1 |
| Fertilizer | $100 | 200 | linear 0.40 | linear 0.40 | $140 | $60 |

### Order Processing

Orders are processed concurrently, one unit at a time between players. Both see the same pre-commit inventory for each unit. If one player can't continue (insufficient funds, shed full), their order stops.

### Town Demand (Automatic Market Drain)

Shops unlock every 3 days, drawn with replacement (max 8 instances):

| Shop | Products consumed (per tick) |
|------|-----------------------------|
| Bakery | EGG, WHEAT |
| Pizza Shop | MILK, TOMATO, WHEAT |
| Brunch Spot | EGG, WHEAT, STRAWBERRY |
| Yarn Store | WOOL (×2) |
| Ice Cream Shop | STRAWBERRY, MILK, WHEAT |
| Pet Cafe | CARROT (×2) |
| Smoothie Shop | STRAWBERRY, MILK |
| Farmers Market | WHEAT, CARROT, TOMATO, STRAWBERRY |

- Shop consumption: every 4 turns per instance
- Town center: consumes 1 of each product (except fertilizer) every 24 turns

---

## 7. Turn Processing Order

1. **Action validation** — atomic PLANT check (if total PLANT requests for a crop > seeds, ALL are blocked)
2. **Player actions** — farmer + hands execute simultaneously for both players
3. **Market actions** — orders processed concurrently, unit-by-unit
4. **Town consumption** — shops and town center drain market inventory
5. **Plant decay** — past-lifespan plants lose yield
6. **End-of-day** (if last turn of day):
   - Plant refresh (watering check, yield accumulation, weed conversion)
   - Animal refresh (feed check, yield accumulation, escape)
   - Weed spawning (0.5% per empty tile)
   - All inventories dumped to shed (overflow discarded)
   - Farmer resets to spawn; hands are removed
   - Shop unlock check

---

## 8. Key Strategic Considerations

### Early Game (Days 0–5)
- Start with $3,000 and one 5×5 quadrant (NW)
- **Carrots** and **wheat** are fast cash — plant immediately
- Consider early **goose** investment (eggs every day from day 4)
- Farmer spawns at (4,4) — the NW shed-access tile

### Mid Game (Days 6–15)
- **Expand land** if tile-starved ($1k for NE, $2k for SW)
- **Tomatoes** start yielding at day 8 (ongoing, every day)
- **Melons** planted early reach maturity here (high base price $250)
- Watch market prices — town shops start unlocking at day 3
- **Hire hands** to parallelize watering/harvesting

### Late Game (Days 16–30)
- Premium products (strawberry, melon, milk, wool) crash hard with oversupply
- Time sells carefully — concurrent sales by both players depress prices
- Ongoing crops that hit max yields start decaying
- Final score = money only, unsold inventory is worthless

### Critical Gotchas
1. **Planting day counts as unwatered** (`consecutive_unwatered = 1`). If not watered that day, the plant dies at end of day.
2. **Seeds are NOT in the shed** — they're in `private["seeds"]` and consumed directly by PLANT.
3. **Shed capacity is 100** — overflow is silently discarded.
4. **Hands are hired daily** and disappear at end of day. Their inventory drops to shed.
5. **LOCKED tiles are passable** but no actions work on them (except shed ops).
6. **BUY_PRODUCT only works for WHEAT and FERTILIZER** — you can't buy back your crops.
7. **Selling at $1 floor** doesn't increase market supply — prices stay depressed.
8. **Animals need WHEAT to feed** — either grow it or buy it.

---

## 9. Configuration Defaults

| Parameter | Default | Notes |
|-----------|---------|-------|
| `episodeSteps` | 720 | 24 turns × 30 days |
| `boardSize` | 10 | 4 quadrants of 5×5 |
| `startingMoney` | 3000 | |
| `maxMarketOrdersPerTurn` | 10 | |
| `turnsPerDay` | 24 | |
| `shedCapacity` | 100 | Excludes seeds |
| `weedSpawnChance` | 0.005 | Per empty tile per end-of-day |
| `townShopUnlockInterval` | 3 | Days between unlocks |
| `townShopSellInterval` | 4 | Turns between shop consumption |
| `townCenterSellInterval` | 24 | Turns between town center buys |
| `farmHandCostMult` | 1 | Hire cost = mult × fib(n) |
| `actTimeout` | 1s | Per-turn timeout |
| `remainingOverageTime` | 60s | Total banked overtime |

---

## 10. Quick Start Template

```python
from kaggle_environments import make


def my_agent(obs, config):
    player = obs["player"]
    farm = obs["farms"][player]
    private = obs["private"]
    day = obs["day"]
    hour = obs["hour"]
    step = obs.get("step", 0)

    fx, fy = farm["farmer"]
    tile = farm["tiles"][fy][fx]
    shed = private["shed"]
    seeds = private["seeds"]
    money = farm["money"]

    farmer_action = ["PASS"]
    market_actions = []

    # Example: buy a carrot seed turn 0, plant, water, harvest
    if step == 0 and money >= 20:
        market_actions.append(["BUY_SEED", "CARROT", 1])
    elif tile is None and seeds.get("CARROT", 0) > 0:
        farmer_action = ["PLANT", "CARROT"]
    elif isinstance(tile, dict) and tile.get("kind") == "PLANT":
        if day - tile["planted_day"] >= 3:  # CARROT max_yield_day
            farmer_action = ["HARVEST"]
        elif not tile["watered_today"]:
            farmer_action = ["WATER"]

    # Sell any carrots in the shed
    if shed.get("CARROT", 0) > 0:
        market_actions.append(["SELL", "CARROT", shed["CARROT"]])

    return {
        "farmer": farmer_action,
        "hands": [],
        "market": market_actions,
    }


if __name__ == "__main__":
    env = make("kaggriculture", debug=True)
    env.run([my_agent, "starter"])
    print(f"Final scores: P0=${env.state[0]['reward']}, P1=${env.state[1]['reward']}")
```

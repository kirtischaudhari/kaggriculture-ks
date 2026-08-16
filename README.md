# 🌾 Kaggriculture — Master Analytics, Visualizer & Strategy Suite

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.13%20%7C%203.14-3776ab?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Kaggle Simulation](https://img.shields.io/badge/Kaggle-Simulation%202026-20beff?style=for-the-badge&logo=kaggle&logoColor=white)](https://www.kaggle.com)
[![Duration](https://img.shields.io/badge/Game%20Duration-30%20Days%20(720%20Turns)-10b981?style=for-the-badge)](kaggriculture.md)
[![Board Size](https://img.shields.io/badge/Farm%20Size-10x10%20(4%20Quadrants)-f59e0b?style=for-the-badge)](web/index.html)

**A complete, high-performance competitive toolkit for the Kaggle Kaggriculture Simulation Competition.**  
Includes an **interactive web visualizer dashboard**, **mathematical market curve modeling**, **modular strategic agent**, and **tournament benchmarking tools**.

[Interactive Visualizer](#-interactive-web-dashboard) • [Game Dynamics](#-game-overview--mechanics) • [Economic Cheat Sheet](#-economic--roi-cheat-sheet) • [Agent Architecture](#-competitive-agent-architecture) • [Strategy Playbook](#-master-strategy-playbook)

</div>

---

## 🗺️ Visual Quadrant Blueprint & Hub Logistics

Each player manages a **10×10 farm grid** divided into four **5×5 quadrants**. The **Shed Hub** is located at the center intersection with direct access from four strategic tiles:

```
                  NORTH (y = 0)
        (0,0)                      (9,0)
          ┌──────────────┬──────────────┐
          │  NW QUAD     │  NE QUAD     │
          │  (25 Tiles)  │  (25 Tiles)  │
          │  ★ UNLOCKED  │  Cost: $1,000│
          │  Spawn: (4,4)│  Target #1   │
WEST      ├──────┬───────┼───────┬──────┤      EAST
(x = 0)   │      │ (4,4) │ (5,4) │      │   (x = 9)
          │      ├───────┼───────┤      │
          │      │ (4,5) │ (5,5) │      │
          ├──────┴───────┴───────┴──────┤
          │  SW QUAD     │  SE QUAD     │
          │  (25 Tiles)  │  (25 Tiles)  │
          │  Cost: $2,000│  Cost: $4,000│
          │  Target #2   │  Target #3   │
          └──────────────┴──────────────┘
        (0,9)                      (9,9)
                  SOUTH (y = 9)

  ★ Shed Direct-Access Nexus: (4,4), (5,4), (4,5), (5,5)
  ★ Farmer always respawns at (4,4) at the start of each in-game day.
```

---

## ⚡ Turn Execution Lifecycle

Every in-game day consists of **24 turns** (hours $0 \dots 23$). The simulation executes each turn with deterministic priority ordering:

```mermaid
graph TD
    A[Start Turn] --> B[1. Action Validation & Atomic Seed Check]
    B -->|Check if sum of PLANT actions <= available seeds| C[2. Worker Simultaneous Execution]
    C -->|Farmer + Hired Hands execute move/plant/water/harvest/feed/care| D[3. Concurrent Market Orders]
    D -->|Unit-by-unit matching from shared pre-commit inventory pool| E[4. Town Demand & Crop Lifespan Decay]
    E -->|Active shops consume recipe ingredients every 4 turns| F{Is Last Turn of Day? (Hour 23)}
    F -->|Yes| G[5. End-of-Day Refresh]
    F -->|No| H[Next Turn]
    G --> G1[Water & Animal Feed Checks]
    G --> G2[Weed Spawning: 0.5% chance per empty tile]
    G --> G3[Inventories dumped to Shed - Cap 100]
    G --> G4[Hired hands dismissed & Farmer respawns at 4,4]
    G --> G5[Town Shop Unlock Check - Every 3 Days]
    G5 --> H
```

---

## 📊 Economic & ROI Cheat Sheet

### 1. Crops Profitability Matrix

| Crop | Seed Cost | Base Price | First Yield | Max Yield Day | Max Yield (Fertilized) | Ongoing? | Yield / Tile / Day |
|:-----|:---------:|:----------:|:-----------:|:-------------:|:----------------------:|:--------:|:------------------:|
| 🌾 **Wheat** | $10 | $25 | Day 2 | Day 4 | 4 (6) | No | 0.80 |
| 🥕 **Carrot** | $20 | $35 | Day 2 | Day 3 | 3 (4) | No | 0.75 |
| 🍅 **Tomato** | $50 | $60 | Day 8 | Day 11 | 4 | Yes (1d) | 0.33 |
| 🍓 **Strawberry** | $100 | $120 | Day 10 | Day 16 | 4 | Yes (2d) | 0.24 |
| 🍈 **Melon** | $80 | $250 | Day 10 | Day 12 | 6 | No | 0.55 |

> **Crucial Rule**: The day a seed is planted counts as unwatered (`consecutive_unwatered = 1`). It **must be watered on the day it is planted**, or it will die and become a weed at end-of-day!

---

### 2. Livestock & Animal Products

| Animal | Purchase Cost | Structure | Product | Product Base | First Yield | Interval | Daily Feed Cost | Max Held |
|:-------|:-------------:|:---------:|:-------:|:------------:|:-----------:|:--------:|:---------------:|:--------:|
| 🪿 **Goose** | $300 | `COOP` | 🥚 Egg | $50 | Day 4 | 1 day | 1 Wheat | 4 |
| 🐄 **Cow** | $400 | `PASTURE` | 🥛 Milk | $160 | Day 8 | 2 days | 1 Wheat | 6 |
| 🐑 **Sheep** | $500 | `PASTURE` | 🧶 Wool | $200 | Day 6 | 3 days | 1 Wheat | 6 |

> **Care Bonus Mechanic**: Performing `FEED` + `CARE` on an animal in the same day banks `+1 pending_care_bonus`. On production day, this bonus is added directly to output yield!

---

## 📈 Mathematical Market Dynamics

Market pricing follows a non-linear sensitivity model centered at baseline inventory $I_0 = 10,000$:

$$\text{Price}(\text{inv}) = \max\left(1.0, \text{Base} + \text{sign} \times \text{Amp} \times f(|\text{inv} - I_0|)\right)$$

Where:
- $\text{sign} = +1$ if $\text{inv} < I_0$ (Scarcity spike)
- $\text{sign} = -1$ if $\text{inv} > I_0$ (Glut depression)
- $\text{Amp} = \frac{\text{Target} \times \text{Base}}{f(T)}$

| Resource | Base Price | Sensitivity $T$ | Scarcity Curve ($< I_0$) | Glut Curve ($> I_0$) | $P(I_0 - T)$ | $P(I_0 + T)$ |
|:---------|:----------:|:---------------:|:------------------------:|:--------------------:|:------------:|:------------:|
| **Wheat** | $25 | 400 | $\text{sqrt } 0.80$ | $\log 0.20$ | **$45** | **$20** |
| **Carrot** | $35 | 450 | $\log 0.20$ | $\text{sqrt } 0.70$ | **$42** | **$10** |
| **Tomato** | $60 | 200 | $\text{linear } 0.40$ | $\text{sqrt } 0.60$ | **$84** | **$24** |
| **Strawberry** | $120 | 100 | $\text{sqrt } 0.70$ | $\text{linear } 1.60$ | **$204** | **$1** |
| **Melon** | $250 | 300 | $\log 0.20$ | $\text{sq } 3.60$ | **$300** | **$1** |
| **Egg** | $50 | 332 | $\text{linear } 0.40$ | $\log 0.20$ | **$70** | **$40** |
| **Milk** | $160 | 122 | $\text{sqrt } 0.60$ | $\text{linear } 1.60$ | **$256** | **$1** |
| **Wool** | $200 | 105 | $\log 0.20$ | $\text{sq } 3.20$ | **$240** | **$1** |
| **Fertilizer**| $100 | 200 | $\text{linear } 0.40$ | $\text{linear } 0.40$ | **$140** | **$60** |

---

## 🖥️ Interactive Web Dashboard

Launch the visualizer dashboard by opening [`web/index.html`](web/index.html) in any modern browser:

```bash
# Option 1: Open directly
start web/index.html

# Option 2: Run a lightweight local HTTP server
py -m http.server 8080 --directory web
# Open http://localhost:8080 in your browser
```

### Dashboard Features:
1. **Interactive 10×10 Farm Grid**: Paint crops, place livestock structures, unlock quadrants, and inspect pathfinding distances to the Shed Hub.
2. **Dynamic Canvas Market Graphs**: Live mathematical plot of price sensitivity curves with interactive inventory sliders.
3. **Crop & Livestock ROI Simulator**: Compare net revenue, seed expenses, daily profit per tile, and fertilizer yield boosts over any custom day horizon.
4. **Town Shop Demand Radar**: Recipe and consumption monitor for all 8 town shop archetypes (Bakery, Pizza Shop, Brunch Spot, etc.).
5. **Phase-by-Phase Strategy Playbook**: Complete breakdown of early, mid, and late-game tactics.

---

## 🤖 Competitive Agent Architecture

```
kaggriculture-ks/
├── web/                      # Interactive Visualizer & Dashboard
│   ├── index.html            # Core layout & tab system
│   ├── style.css             # Glassmorphism dark mode UI
│   └── app.js                # Mathematical simulation & canvas plotting engine
├── src/                      # Modular Competition Agent Framework
│   ├── __init__.py           # Export root
│   ├── constants.py          # Typed parameters, pricing equations & rules
│   ├── pathfinding.py        # BFS shortest path routing & coordinate helpers
│   ├── strategy.py           # Strategic decision engine & multi-worker dispatcher
│   └── agent.py              # Official Kaggle simulation agent entrypoint
├── kaggriculture.md          # Official competition reference manual
├── test_kaggriculture.py     # Environment probe and state validator
└── benchmark_agent.py        # Automated tournament testing suite
```

### Running Locally & Benchmarking

```bash
# Run environment validation and probe match
py test_kaggriculture.py

# Run tournament benchmark against starter baselines
py benchmark_agent.py
```

---

## 🏆 Master Strategy Playbook

### Phase 1: The Cashflow Snowball (Days 0–5)
- **Carrot Sprints**: Plant 15–20 carrots on Day 0. Water them immediately to avoid weed conversion. Carrots return **425% ROI in 3 days** ($105 gross per $20 seed).
- **Wheat Feed Buffer**: Plant 4–5 wheat for Day 4 harvest to feed livestock for $0 cost.
- **Fibonacci Worker Discipline**: Hire 0–1 hand on Days 0–2. Farmer has 24 actions, sufficient for the initial 25-tile NW quad.
- **First Land Unlock**: Unlock **NE Quadrant ($1,000)** by Day 3–4.

### Phase 2: Industrialization & Livestock Scaling (Days 6–18)
- **Fibonacci Hand Scaling**: Hire 2–4 hands daily ($\text{Cost} = \$1 + \$1 + \$2 + \$3 = \$7\text{ total}$). Dispatch 1 harvester, 2 waterers, 1 planter.
- **Care Bonus Engine**: Build 2 Coops (Geese) and 1 Pasture (Cow). Daily `FEED` + `CARE` multiplies Egg ($50) and Milk ($160) yields.
- **Town Shop Arbitrage**: Track `obs["town"]["unlocked_shops"]`. When shops drain specific ingredients, sell into scarcity spikes at $200+ prices.
- **Unlock SW ($2,000) & SE ($4,000)**: Expand to all 100 tiles once cash exceeds $2,500.

### Phase 3: Late Game Liquidation & Victory (Days 19–30)
- **Cease Long-Cycle Crops**: Do not plant Melons or Strawberries after Day 20.
- **Stagger Sales**: Avoid dumping 50+ units in a single turn, which crashes market price to the $1 floor. Stagger sales across turns.
- **Total Liquidation**: Unsold inventory on Day 30 is worth **$0**. Execute `SELL` orders for all remaining crops, eggs, milk, wool, and fertilizer on Days 28–29.
- **Stop Hiring on Day 29**: Conserve all cash for final score evaluation.

---

<div align="center">
  <sub>Built for the Kaggle Kaggriculture Competition 2026.</sub>
</div>

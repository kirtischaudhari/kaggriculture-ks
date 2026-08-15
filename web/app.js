/**
 * Kaggriculture Interactive Master Strategy & Simulation Visualizer Engine
 */

// --- 1. CONFIGURATION & CONSTANTS ---
const I0 = 10000; // Baseline market inventory
const PRICE_FLOOR = 1.0;

function evaluateFunction(funcName, x) {
  if (x <= 0) return 0;
  switch (funcName) {
    case 'linear':
      return x;
    case 'sq':
      return x * x;
    case 'sqrt':
      return Math.sqrt(x);
    case 'log':
      return Math.log(x + 1);
    case 'log10':
      return Math.log10(x + 1);
    default:
      return x;
  }
}

function calculatePrice(commKey, inventory) {
  const meta = COMMODITY_DATA[commKey];
  if (!meta) return 0;

  const base = meta.base;
  const T = meta.T;
  const diff = inventory - I0;

  if (diff === 0) return base;

  const isBelow = diff < 0;
  const config = isBelow ? meta.below : meta.above;
  const sign = isBelow ? 1 : -1;

  const fT = evaluateFunction(config.func, T);
  const amp = (config.target * base) / (fT || 1);
  const fDiff = evaluateFunction(config.func, Math.abs(diff));

  let price = base + sign * amp * fDiff;
  return Math.max(PRICE_FLOOR, price);
}

const COMMODITY_DATA = {
  WHEAT: {
    name: 'Wheat',
    base: 25,
    T: 400,
    below: { func: 'sqrt', target: 0.80 },
    above: { func: 'log', target: 0.20 },
    p_below_T: 45,
    p_above_T: 20,
    type: 'CROP',
    seedCost: 10,
    icon: '🌾',
    firstYield: 2,
    maxYieldDay: 4,
    maxYield: 6,
    ongoing: false
  },
  CARROT: {
    name: 'Carrot',
    base: 35,
    T: 450,
    below: { func: 'log', target: 0.20 },
    above: { func: 'sqrt', target: 0.70 },
    p_below_T: 42,
    p_above_T: 10,
    type: 'CROP',
    seedCost: 20,
    icon: '🥕',
    firstYield: 2,
    maxYieldDay: 3,
    maxYield: 4,
    ongoing: false
  },
  TOMATO: {
    name: 'Tomato',
    base: 60,
    T: 200,
    below: { func: 'linear', target: 0.40 },
    above: { func: 'sqrt', target: 0.60 },
    p_below_T: 84,
    p_above_T: 24,
    type: 'CROP',
    seedCost: 50,
    icon: '🍅',
    firstYield: 8,
    maxYieldDay: 11,
    maxYield: 4,
    ongoing: true,
    interval: 1
  },
  STRAWBERRY: {
    name: 'Strawberry',
    base: 120,
    T: 100,
    below: { func: 'sqrt', target: 0.70 },
    above: { func: 'linear', target: 1.60 },
    p_below_T: 204,
    p_above_T: 1,
    type: 'CROP',
    seedCost: 100,
    icon: '🍓',
    firstYield: 10,
    maxYieldDay: 16,
    maxYield: 4,
    ongoing: true,
    interval: 2
  },
  MELON: {
    name: 'Melon',
    base: 250,
    T: 300,
    below: { func: 'log', target: 0.20 },
    above: { func: 'sq', target: 3.60 },
    p_below_T: 300,
    p_above_T: 1,
    type: 'CROP',
    seedCost: 80,
    icon: '🍈',
    firstYield: 10,
    maxYieldDay: 12,
    maxYield: 6,
    ongoing: false
  },
  EGG: {
    name: 'Egg',
    base: 50,
    T: 332,
    below: { func: 'linear', target: 0.40 },
    above: { func: 'log', target: 0.20 },
    p_below_T: 70,
    p_above_T: 40,
    type: 'ANIMAL_PRODUCT',
    cost: 300,
    icon: '🥚',
    animal: 'GOOSE',
    firstYield: 4,
    interval: 1,
    structure: 'COOP'
  },
  MILK: {
    name: 'Milk',
    base: 160,
    T: 122,
    below: { func: 'sqrt', target: 0.60 },
    above: { func: 'linear', target: 1.60 },
    p_below_T: 256,
    p_above_T: 1,
    type: 'ANIMAL_PRODUCT',
    cost: 400,
    icon: '🥛',
    animal: 'COW',
    firstYield: 8,
    interval: 2,
    structure: 'PASTURE'
  },
  WOOL: {
    name: 'Wool',
    base: 200,
    T: 105,
    below: { func: 'log', target: 0.20 },
    above: { func: 'sq', target: 3.20 },
    p_below_T: 240,
    p_above_T: 1,
    type: 'ANIMAL_PRODUCT',
    cost: 500,
    icon: '🧶',
    animal: 'SHEEP',
    firstYield: 6,
    interval: 3,
    structure: 'PASTURE'
  },
  FERTILIZER: {
    name: 'Fertilizer',
    base: 100,
    T: 200,
    below: { func: 'linear', target: 0.40 },
    above: { func: 'linear', target: 0.40 },
    p_below_T: 140,
    p_above_T: 60,
    type: 'SUPPLY',
    icon: '🧪'
  }
};

const TOWN_SHOPS = [
  { name: 'Bakery', icon: '🥖', recipe: 'EGG + WHEAT', interval: 'Every 4 turns' },
  { name: 'Pizza Shop', icon: '🍕', recipe: 'MILK + TOMATO + WHEAT', interval: 'Every 4 turns' },
  { name: 'Brunch Spot', icon: '🥞', recipe: 'EGG + WHEAT + STRAWBERRY', interval: 'Every 4 turns' },
  { name: 'Yarn Store', icon: '🧶', recipe: 'WOOL (×2)', interval: 'Every 4 turns' },
  { name: 'Ice Cream Shop', icon: '🍦', recipe: 'STRAWBERRY + MILK + WHEAT', interval: 'Every 4 turns' },
  { name: 'Pet Cafe', icon: '🐾', recipe: 'CARROT (×2)', interval: 'Every 4 turns' },
  { name: 'Smoothie Shop', icon: '🥤', recipe: 'STRAWBERRY + MILK', interval: 'Every 4 turns' },
  { name: 'Farmers Market', icon: '🧺', recipe: 'WHEAT + CARROT + TOMATO + STRAWBERRY', interval: 'Every 4 turns' }
];

// --- 2. TAB NAVIGATION ---
document.querySelectorAll('.nav-item').forEach(button => {
  button.addEventListener('click', () => {
    document.querySelectorAll('.nav-item').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));

    button.classList.add('active');
    const tabId = button.getAttribute('data-tab');
    const targetPanel = document.getElementById(`tab-${tabId}`);
    if (targetPanel) targetPanel.classList.add('active');

    // Update Header Titles
    const titles = {
      'live-sim': ['Live Simulation Player & Visualizer', 'Official pixel-art simulation visualizer: dual 10x10 farm fields, Town Center shops & geese, and real-time market trading'],
      'overview': ['Competition Overview & Analytics', 'Real-time simulation dynamics, market modeling, crop lifecycles, and tactical optimization'],
      'farm-grid': ['10×10 Farm Grid Visualizer', 'Interactive quadrant layout, shed logistics hub, crop growth stages, and worker pathfinding'],
      'market-curves': ['Market Pricing Dynamics', 'Interactive mathematical sensitivity curves and Town Demand drain simulations'],
      'roi-calculator': ['Crop & Animal ROI Engine', 'Compare timelines, gross margins, fertilizer bonuses, and net cashflow yields'],
      'town-demand': ['Town Demand & Recipe Radar', 'Automated shop consumption schedules, price elevation effects, and demand tracking'],
      'strategy-engine': ['Master Strategy Playbook', 'Optimal phase-by-phase tactical roadmaps from Day 0 snowballs to final liquidation']
    };

    if (titles[tabId]) {
      document.getElementById('current-tab-title').textContent = titles[tabId][0];
      document.getElementById('current-tab-subtitle').textContent = titles[tabId][1];
    }

    if (tabId === 'market-curves') {
      drawMarketCurve();
    }
  });
});

// --- 3. 10x10 FARM GRID ENGINE ---
const farmGridBoard = document.getElementById('farm-grid-board');
const tilesState = Array(10).fill(null).map(() => Array(10).fill(null));
let selectedTile = { x: 4, y: 4 };
let unlockedQuads = { NW: true, NE: false, SW: false, SE: false };

function getQuadrant(x, y) {
  if (x < 5 && y < 5) return 'NW';
  if (x >= 5 && y < 5) return 'NE';
  if (x < 5 && y >= 5) return 'SW';
  return 'SE';
}

function isShedAccess(x, y) {
  return (x === 4 && y === 4) || (x === 5 && y === 4) || (x === 4 && y === 5) || (x === 5 && y === 5);
}

function getDistanceToShed(x, y) {
  // Distance to closest shed access tile
  const shedTiles = [[4,4], [5,4], [4,5], [5,5]];
  let minDist = Infinity;
  for (const [sx, sy] of shedTiles) {
    const d = Math.abs(x - sx) + Math.abs(y - sy);
    if (d < minDist) minDist = d;
  }
  return minDist;
}

function renderFarmGrid() {
  farmGridBoard.innerHTML = '';
  for (let y = 0; y < 10; y++) {
    for (let x = 0; x < 10; x++) {
      const tileDiv = document.createElement('div');
      tileDiv.className = 'farm-tile';
      tileDiv.dataset.x = x;
      tileDiv.dataset.y = y;

      const quad = getQuadrant(x, y);
      const isLocked = !unlockedQuads[quad];
      if (isLocked) tileDiv.classList.add('tile-locked');
      if (isShedAccess(x, y)) tileDiv.classList.add('tile-shed-access');
      if (x === 4 && y === 4) tileDiv.classList.add('tile-farmer');
      if (selectedTile.x === x && selectedTile.y === y) tileDiv.classList.add('selected');

      const content = tilesState[y][x];
      let icon = '';
      if (content) {
        if (content === 'WEED') icon = '🌿';
        else if (content === 'GOOSE') icon = '🪿';
        else if (content === 'COW') icon = '🐄';
        else if (content === 'SHEEP') icon = '🐑';
        else if (COMMODITY_DATA[content]) icon = COMMODITY_DATA[content].icon;
      }

      tileDiv.innerHTML = `
        <span class="tile-icon">${icon}</span>
        <span class="tile-coord-tag">${x},${y}</span>
      `;

      tileDiv.addEventListener('click', () => {
        const brush = document.getElementById('grid-brush-select').value;
        if (brush === 'EMPTY') {
          tilesState[y][x] = null;
        } else {
          tilesState[y][x] = brush;
        }
        selectedTile = { x, y };
        renderFarmGrid();
        updateTileInspector(x, y);
      });

      farmGridBoard.appendChild(tileDiv);
    }
  }
}

function updateTileInspector(x, y) {
  const quad = getQuadrant(x, y);
  const isLocked = !unlockedQuads[quad];
  const isShed = isShedAccess(x, y);
  const tileContent = tilesState[y][x];
  const dist = getDistanceToShed(x, y);

  document.getElementById('inspected-coords').textContent = `Coord: (${x}, ${y})`;
  document.getElementById('insp-quad').textContent = `${quad} Quadrant ${isLocked ? '(LOCKED)' : '(Active)'}`;
  document.getElementById('insp-quad').className = `field-val ${isLocked ? 'text-rose' : 'text-cyan'}`;

  let typeDesc = 'Empty Tillable Soil';
  if (isLocked) typeDesc = 'Locked Land (Passable, non-usable)';
  else if (tileContent) typeDesc = `${tileContent} (${COMMODITY_DATA[tileContent]?.type || 'Special'})`;
  document.getElementById('insp-type').textContent = typeDesc;

  document.getElementById('insp-shed').textContent = isShed ? 'Direct Adjacent Access' : 'No Direct Access';
  document.getElementById('insp-shed').className = `field-val ${isShed ? 'text-emerald' : 'text-muted'}`;

  document.getElementById('insp-water').textContent = tileContent && !isLocked ? 'Watered (Turn 0)' : 'N/A';
  document.getElementById('insp-yield').textContent = tileContent && !isLocked ? 'Growing / Ready' : '0 units';
  document.getElementById('insp-dist').textContent = dist === 0 ? '0 steps (Shed Hub)' : `${dist} steps`;
}

// Quadrant toggle controls
['nw', 'ne', 'sw', 'se'].forEach(q => {
  const btn = document.getElementById(`btn-unlock-${q}`);
  if (btn) {
    btn.addEventListener('click', () => {
      const qKey = q.toUpperCase();
      unlockedQuads[qKey] = !unlockedQuads[qKey];
      btn.classList.toggle('active', unlockedQuads[qKey]);
      renderFarmGrid();
      updateTileInspector(selectedTile.x, selectedTile.y);
    });
  }
});

document.getElementById('btn-reset-grid').addEventListener('click', () => {
  for (let y = 0; y < 10; y++) {
    for (let x = 0; x < 10; x++) {
      tilesState[y][x] = null;
    }
  }
  renderFarmGrid();
  updateTileInspector(selectedTile.x, selectedTile.y);
});

document.getElementById('btn-auto-fill').addEventListener('click', () => {
  unlockedQuads.NW = true;
  unlockedQuads.NE = true;
  document.getElementById('btn-unlock-ne').classList.add('active');

  // Fill optimal layout: Carrots + Wheat + Gooses near shed
  for (let y = 0; y < 5; y++) {
    for (let x = 0; x < 5; x++) {
      if (x <= 2) tilesState[y][x] = 'CARROT';
      else if (x <= 4) tilesState[y][x] = 'WHEAT';
    }
  }
  tilesState[3][3] = 'GOOSE';
  tilesState[3][4] = 'COW';

  renderFarmGrid();
  updateTileInspector(selectedTile.x, selectedTile.y);
});

// --- 4. MARKET PRICING & CANVAS GRAPH ---
let currentCommodity = 'WHEAT';
let currentMarketInv = 10000;

const canvas = document.getElementById('market-chart');
const ctx = canvas.getContext('2d');

function drawMarketCurve() {
  if (!canvas || !ctx) return;
  const width = canvas.width;
  const height = canvas.height;
  ctx.clearRect(0, 0, width, height);

  const meta = COMMODITY_DATA[currentCommodity];
  if (!meta) return;

  const minInv = 8000;
  const maxInv = 12000;

  // Calculate curve points
  const points = [];
  let maxPrice = 0;
  for (let inv = minInv; inv <= maxInv; inv += 20) {
    const p = calculatePrice(currentCommodity, inv);
    if (p > maxPrice) maxPrice = p;
    points.push({ inv, price: p });
  }
  maxPrice = Math.max(maxPrice * 1.15, meta.base * 1.5, 50);

  const paddingLeft = 60;
  const paddingRight = 40;
  const paddingTop = 30;
  const paddingBottom = 40;
  const plotW = width - paddingLeft - paddingRight;
  const plotH = height - paddingTop - paddingBottom;

  // Grid Lines
  ctx.strokeStyle = 'rgba(255, 255, 255, 0.07)';
  ctx.lineWidth = 1;

  // Horizontal price lines
  const gridSteps = 4;
  for (let i = 0; i <= gridSteps; i++) {
    const priceVal = (maxPrice / gridSteps) * i;
    const y = height - paddingBottom - (priceVal / maxPrice) * plotH;
    ctx.beginPath();
    ctx.moveTo(paddingLeft, y);
    ctx.lineTo(width - paddingRight, y);
    ctx.stroke();

    ctx.fillStyle = '#64748b';
    ctx.font = '10px JetBrains Mono';
    ctx.textAlign = 'right';
    ctx.fillText(`$${priceVal.toFixed(0)}`, paddingLeft - 8, y + 3);
  }

  // Vertical inventory lines
  const invSteps = [8000, 9000, 10000, 11000, 12000];
  invSteps.forEach(invVal => {
    const x = paddingLeft + ((invVal - minInv) / (maxInv - minInv)) * plotW;
    ctx.beginPath();
    ctx.moveTo(x, paddingTop);
    ctx.lineTo(x, height - paddingBottom);
    ctx.stroke();

    ctx.fillStyle = '#64748b';
    ctx.font = '10px JetBrains Mono';
    ctx.textAlign = 'center';
    ctx.fillText(invVal.toLocaleString(), x, height - paddingBottom + 16);
  });

  // Base Price Line
  const basePriceY = height - paddingBottom - (meta.base / maxPrice) * plotH;
  ctx.strokeStyle = 'rgba(245, 158, 11, 0.4)';
  ctx.setLineDash([4, 4]);
  ctx.beginPath();
  ctx.moveTo(paddingLeft, basePriceY);
  ctx.lineTo(width - paddingRight, basePriceY);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = '#f59e0b';
  ctx.fillText(`Base: $${meta.base}`, width - paddingRight - 10, basePriceY - 6);

  // Plot Curve Gradient
  const grad = ctx.createLinearGradient(0, paddingTop, 0, height - paddingBottom);
  grad.addColorStop(0, '#06b6d4');
  grad.addColorStop(1, '#10b981');

  ctx.strokeStyle = grad;
  ctx.lineWidth = 3;
  ctx.beginPath();
  points.forEach((pt, idx) => {
    const x = paddingLeft + ((pt.inv - minInv) / (maxInv - minInv)) * plotW;
    const y = height - paddingBottom - (pt.price / maxPrice) * plotH;
    if (idx === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.stroke();

  // Highlight Current Simulated Inventory Point
  const simPrice = calculatePrice(currentCommodity, currentMarketInv);
  const curX = paddingLeft + ((currentMarketInv - minInv) / (maxInv - minInv)) * plotW;
  const curY = height - paddingBottom - (simPrice / maxPrice) * plotH;

  // Glow Circle
  ctx.fillStyle = '#10b981';
  ctx.shadowColor = '#10b981';
  ctx.shadowBlur = 15;
  ctx.beginPath();
  ctx.arc(curX, curY, 6, 0, Math.PI * 2);
  ctx.fill();
  ctx.shadowBlur = 0; // reset

  // Update UI Elements
  document.getElementById('sim-price-val').textContent = `$${simPrice.toFixed(2)}`;
  document.getElementById('plot-title').textContent = `${meta.name} Price Dynamics Curve`;
  document.getElementById('plot-formula').textContent = 
    `Base: $${meta.base} | Sensitivity T = ${meta.T} | Scarcity: ${meta.below.func}(${meta.below.target}) | Glut: ${meta.above.func}(${meta.above.target})`;
}

// Commodity Tabs
document.querySelectorAll('.comm-tab').forEach(tab => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.comm-tab').forEach(t => t.classList.remove('active'));
    tab.classList.add('active');
    currentCommodity = tab.getAttribute('data-comm');
    drawMarketCurve();
  });
});

// Market Slider
const marketSlider = document.getElementById('market-inv-slider');
marketSlider.addEventListener('input', (e) => {
  currentMarketInv = parseInt(e.target.value, 10);
  document.getElementById('market-inv-display').textContent = `${currentMarketInv.toLocaleString()} units (${currentMarketInv < 10000 ? 'Scarcity' : currentMarketInv > 10000 ? 'Glut' : 'Baseline'})`;
  drawMarketCurve();
});

// Render Market Reference Table
function renderMarketTable() {
  const tbody = document.getElementById('market-table-body');
  tbody.innerHTML = '';
  Object.keys(COMMODITY_DATA).forEach(k => {
    const m = COMMODITY_DATA[k];
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>${m.icon} ${m.name}</strong></td>
      <td class="text-cyan">$${m.base}</td>
      <td>${m.T}</td>
      <td>${m.below.func} ${m.below.target}</td>
      <td>${m.above.func} ${m.above.target}</td>
      <td class="text-emerald">$${m.p_below_T}</td>
      <td class="text-amber">$${m.p_above_T}</td>
      <td>$1.00</td>
    `;
    tbody.appendChild(tr);
  });
}

// --- 5. CROP & ANIMAL ROI CALCULATOR ENGINE ---
function calculateROI() {
  const days = parseInt(document.getElementById('roi-days-slider').value, 10);
  const tiles = parseInt(document.getElementById('roi-tiles-slider').value, 10);
  const fert = document.getElementById('roi-fert-select').value;
  const care = document.getElementById('roi-care-select').value;

  const results = [];

  // Crops
  const cropKeys = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON'];
  cropKeys.forEach(k => {
    const m = COMMODITY_DATA[k];
    let totalRevenue = 0;
    let totalCost = 0;
    let totalHarvests = 0;

    if (!m.ongoing) {
      // One-time crop
      const cycleDays = m.maxYieldDay; // harvest at max yield
      const cycles = Math.floor(days / cycleDays);
      const yieldPerCycle = fert === 'always' ? m.maxYield : (k === 'WHEAT' ? 4 : k === 'CARROT' ? 3 : m.maxYield);
      const seedsUsed = cycles * tiles;
      totalCost = seedsUsed * m.seedCost;
      const totalUnits = seedsUsed * yieldPerCycle;
      totalRevenue = totalUnits * m.base;
      totalHarvests = cycles;
    } else {
      // Ongoing crop
      const seedsUsed = tiles;
      totalCost = seedsUsed * m.seedCost;
      if (days >= m.firstYield) {
        const yieldDays = days - m.firstYield;
        const harvests = Math.min(m.maxYield, Math.floor(yieldDays / m.interval) + 1);
        const unitsPerHarvest = fert === 'always' ? 2 : 1;
        const totalUnits = harvests * tiles * unitsPerHarvest;
        totalRevenue = totalUnits * m.base;
        totalHarvests = harvests;
      }
    }

    const netProfit = totalRevenue - totalCost;
    const profitPerTileDay = netProfit / (tiles * days);

    results.push({
      key: k,
      name: m.name,
      icon: m.icon,
      type: 'Crop',
      revenue: totalRevenue,
      cost: totalCost,
      netProfit,
      profitPerTileDay,
      harvests: totalHarvests
    });
  });

  // Animals
  const animalKeys = ['EGG', 'MILK', 'WOOL'];
  animalKeys.forEach(k => {
    const m = COMMODITY_DATA[k];
    const animalCost = tiles * m.cost;
    const wheatFeedCost = tiles * days * 25; // 1 wheat/day @ $25 base
    const totalCost = animalCost + wheatFeedCost;

    let totalUnits = 0;
    if (days >= m.firstYield) {
      const activeDays = days - m.firstYield;
      const harvests = Math.floor(activeDays / m.interval) + 1;
      const careMultiplier = (care === 'feed_care') ? 1.5 : 1.0;
      totalUnits = harvests * tiles * careMultiplier;
    }
    const totalRevenue = totalUnits * m.base;
    const netProfit = totalRevenue - totalCost;
    const profitPerTileDay = netProfit / (tiles * days);

    results.push({
      key: k,
      name: `${m.animal} (${m.name})`,
      icon: m.icon,
      type: 'Animal',
      revenue: totalRevenue,
      cost: totalCost,
      netProfit,
      profitPerTileDay,
      harvests: totalUnits
    });
  });

  // Sort by net profit descending
  results.sort((a, b) => b.netProfit - a.netProfit);

  // Render cards
  const container = document.getElementById('roi-cards-list');
  container.innerHTML = '';
  results.forEach((item, index) => {
    const card = document.createElement('div');
    card.className = 'roi-item-card';
    card.innerHTML = `
      <div class="roi-item-info">
        <span class="roi-item-icon">${item.icon}</span>
        <div>
          <div class="roi-item-name">#${index + 1} ${item.name}</div>
          <div class="roi-item-sub">${item.type} · ${tiles} tiles over ${days} days</div>
        </div>
      </div>
      <div class="roi-item-metrics">
        <div class="roi-metric-box">
          <span class="roi-m-label">Gross Revenue</span>
          <span class="roi-m-val text-cyan">$${item.revenue.toLocaleString()}</span>
        </div>
        <div class="roi-metric-box">
          <span class="roi-m-label">Total Expense</span>
          <span class="roi-m-val text-rose">$${item.cost.toLocaleString()}</span>
        </div>
        <div class="roi-metric-box">
          <span class="roi-m-label">Net Profit</span>
          <span class="roi-m-val ${item.netProfit >= 0 ? 'text-emerald' : 'text-rose'}">$${item.netProfit.toLocaleString()}</span>
        </div>
        <div class="roi-metric-box">
          <span class="roi-m-label">Daily Yield / Tile</span>
          <span class="roi-m-val text-amber">$${item.profitPerTileDay.toFixed(2)}/d</span>
        </div>
      </div>
    `;
    container.appendChild(card);
  });
}

// ROI slider listeners
document.getElementById('roi-days-slider').addEventListener('input', (e) => {
  document.getElementById('roi-days-val').textContent = e.target.value;
  calculateROI();
});
document.getElementById('roi-tiles-slider').addEventListener('input', (e) => {
  document.getElementById('roi-tiles-val').textContent = e.target.value;
  calculateROI();
});
document.getElementById('roi-fert-select').addEventListener('change', calculateROI);
document.getElementById('roi-care-select').addEventListener('change', calculateROI);

// --- 6. TOWN SHOPS RENDERER ---
function renderTownShops() {
  const container = document.getElementById('town-shops-container');
  container.innerHTML = '';
  TOWN_SHOPS.forEach(shop => {
    const div = document.createElement('div');
    div.className = 'shop-card';
    div.innerHTML = `
      <div class="shop-name">${shop.icon} ${shop.name}</div>
      <div class="shop-recipe">Recipe: ${shop.recipe}</div>
      <div class="shop-freq">${shop.interval}</div>
    `;
    container.appendChild(div);
  });
}

// --- INITIALIZATION ---
window.addEventListener('DOMContentLoaded', () => {
  renderFarmGrid();
  updateTileInspector(4, 4);
  renderMarketTable();
  drawMarketCurve();
  calculateROI();
  renderTownShops();
});

// Resize handler for Canvas
window.addEventListener('resize', () => {
  drawMarketCurve();
});

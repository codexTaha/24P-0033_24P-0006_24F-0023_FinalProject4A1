// csp.js — Constraint Satisfaction: Coin Placement

class CSPModule {
  constructor(minDistance = 3, numCoins = 8) {
    this.minDistance = minDistance;
    this.numCoins = numCoins;
  }

  placeCoins(maze, occupiedCells = []) {
    const rows = maze.length, cols = maze[0].length;
    const domain = [];
    for (let r = 1; r < rows-1; r++) for (let c = 1; c < cols-1; c++) {
      if (maze[r][c] === 0 && !occupiedCells.some(([or,oc]) => or===r&&oc===c))
        domain.push([r,c]);
    }
    // shuffle
    for (let i = domain.length-1; i > 0; i--) {
      const j = Math.floor(Math.random()*(i+1));
      [domain[i],domain[j]] = [domain[j],domain[i]];
    }
    const placed = [];
    const t0 = performance.now();
    this._bt(domain, placed, this.numCoins);
    return { coins: placed, timeMs: (performance.now()-t0).toFixed(2) };
  }

  _bt(domain, placed, target) {
    if (placed.length === target) return true;
    for (const cell of domain) {
      if (this._ok(cell, placed)) {
        placed.push(cell);
        const reduced = domain.filter(d => !(d[0]===cell[0]&&d[1]===cell[1]) && this._man(d,cell) >= this.minDistance);
        if (this._bt(reduced, placed, target)) return true;
        placed.pop();
      }
    }
    return false;
  }

  _ok(cell, placed) {
    return placed.every(p => this._man(cell, p) >= this.minDistance);
  }

  static placeRandom(maze, occupiedCells = [], numCoins = 8) {
    const domain = [];
    for (let r = 1; r < maze.length-1; r++) for (let c = 1; c < maze[0].length-1; c++)
      if (maze[r][c] === 0 && !occupiedCells.some(([or,oc]) => or===r&&oc===c)) domain.push([r,c]);
    return domain.sort(() => Math.random()-0.5).slice(0, numCoins);
  }

  static analyzeCoins(coins) {
    if (coins.length < 2) return { minDist: 0, avgDist: 0, violations: 0 };
    let minDist = Infinity, total = 0, pairs = 0, violations = 0;
    for (let i = 0; i < coins.length; i++) for (let j = i+1; j < coins.length; j++) {
      const d = Math.abs(coins[i][0]-coins[j][0]) + Math.abs(coins[i][1]-coins[j][1]);
      minDist = Math.min(minDist, d); total += d; pairs++;
      if (d < 3) violations++;
    }
    return { minDist, avgDist: (total/pairs).toFixed(2), violations };
  }

  _man(a, b) { return Math.abs(a[0]-b[0]) + Math.abs(a[1]-b[1]); }
}

window.CSPModule = CSPModule;

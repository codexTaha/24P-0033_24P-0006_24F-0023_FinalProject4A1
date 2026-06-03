// maze.js — Core maze generation: DFS, BFS, Prim's
const WALL = 1, PATH = 0;

class MazeGenerator {
  constructor(rows = 21, cols = 21) {
    this.rows = rows % 2 === 0 ? rows + 1 : rows;
    this.cols = cols % 2 === 0 ? cols + 1 : cols;
  }

  _make() { return Array.from({ length: this.rows }, () => Array(this.cols).fill(WALL)); }

  _neighbors(r, c, step = 2) {
    const n = [];
    for (const [dr, dc] of [[-step,0],[step,0],[0,-step],[0,step]]) {
      const nr = r + dr, nc = c + dc;
      if (nr >= 0 && nr < this.rows && nc >= 0 && nc < this.cols) n.push([nr, nc]);
    }
    return n;
  }

  generateDFS() {
    const m = this._make();
    const vis = Array.from({ length: this.rows }, () => Array(this.cols).fill(false));
    m[1][1] = PATH; vis[1][1] = true;
    const stack = [[1, 1]];
    while (stack.length) {
      const [r, c] = stack[stack.length - 1];
      const nb = this._neighbors(r, c).filter(([nr, nc]) => !vis[nr][nc]);
      if (nb.length) {
        const [nr, nc] = nb[Math.floor(Math.random() * nb.length)];
        m[(r+nr)>>1][(c+nc)>>1] = PATH; m[nr][nc] = PATH;
        vis[nr][nc] = true; stack.push([nr, nc]);
      } else stack.pop();
    }
    return m;
  }

  generateBFS() {
    const m = this._make();
    const vis = Array.from({ length: this.rows }, () => Array(this.cols).fill(false));
    m[1][1] = PATH; vis[1][1] = true;
    const q = [[1, 1]];
    while (q.length) {
      const [r, c] = q.shift();
      const nb = this._neighbors(r, c).filter(([nr, nc]) => !vis[nr][nc]);
      nb.sort(() => Math.random() - 0.5);
      for (const [nr, nc] of nb) {
        if (!vis[nr][nc]) {
          m[(r+nr)>>1][(c+nc)>>1] = PATH; m[nr][nc] = PATH;
          vis[nr][nc] = true; q.push([nr, nc]);
        }
      }
    }
    return m;
  }

  generatePrims() {
    const m = this._make();
    const inMaze = Array.from({ length: this.rows }, () => Array(this.cols).fill(false));
    m[1][1] = PATH; inMaze[1][1] = true;
    let frontier = this._neighbors(1, 1);
    while (frontier.length) {
      const idx = Math.floor(Math.random() * frontier.length);
      const [r, c] = frontier.splice(idx, 1)[0];
      if (inMaze[r][c]) continue;
      const nb = this._neighbors(r, c).filter(([nr, nc]) => inMaze[nr][nc]);
      if (nb.length) {
        const [nr, nc] = nb[Math.floor(Math.random() * nb.length)];
        m[(r+nr)>>1][(c+nc)>>1] = PATH; m[r][c] = PATH;
        inMaze[r][c] = true;
        for (const n of this._neighbors(r, c)) if (!inMaze[n[0]][n[1]]) frontier.push(n);
      }
    }
    return m;
  }

  generate(algo) {
    const t0 = performance.now();
    const maze = algo === 'dfs' ? this.generateDFS() : algo === 'bfs' ? this.generateBFS() : this.generatePrims();
    return { maze, timeMs: (performance.now() - t0).toFixed(1) };
  }

  static analyze(maze) {
    const rows = maze.length, cols = maze[0].length;
    let dead = 0, branch = 0, pathCount = 0;
    for (let r = 1; r < rows-1; r++) for (let c = 1; c < cols-1; c++) {
      if (maze[r][c] === PATH) {
        pathCount++;
        const open = [[-1,0],[1,0],[0,-1],[0,1]].filter(([dr,dc]) => maze[r+dr]?.[c+dc] === PATH).length;
        if (open === 1) dead++;
        if (open >= 3) branch++;
      }
    }
    const dist = new Map(); const key = (r, c) => r * 1000 + c;
    dist.set(key(1,1), 0); const q = [[1,1]];
    while (q.length) {
      const [r, c] = q.shift();
      for (const [dr,dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
        const nr=r+dr, nc=c+dc, k=key(nr,nc);
        if (maze[nr]?.[nc] === PATH && !dist.has(k)) { dist.set(k, dist.get(key(r,c))+1); q.push([nr,nc]); }
      }
    }
    const longest = dist.size ? Math.max(...dist.values()) : 0;
    return { dead, branch, pathCount, branching: (branch/Math.max(pathCount,1)).toFixed(3), longest };
  }

  // Draw maze to canvas — light theme colors
  static draw(canvas, maze, options = {}) {
    const rows = maze.length, cols = maze[0].length;
    const cell = options.cellSize || Math.max(4, Math.floor(300 / Math.max(rows, cols)));
    canvas.width = cols * cell; canvas.height = rows * cell;
    const ctx = canvas.getContext('2d');
    // wall = warm dark, path = paper white
    const wallC  = options.wallColor || '#2d2a24';
    const pathC  = options.pathColor || '#faf9f6';
    ctx.fillStyle = wallC; ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = pathC;
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++)
      if (maze[r][c] === PATH) ctx.fillRect(c*cell, r*cell, cell, cell);
    // Start dot (green)
    ctx.fillStyle = '#16a34a'; ctx.fillRect(cell, cell, cell, cell);
    // End dot (orange)
    ctx.fillStyle = '#ea580c'; ctx.fillRect((cols-2)*cell, (rows-2)*cell, cell, cell);
    return cell;
  }

  // Animated DFS generation
  static async animateDFS(canvas, rows, cols, handle, delay = 12) {
    const maze = Array.from({ length: rows }, () => Array(cols).fill(WALL));
    const vis  = Array.from({ length: rows }, () => Array(cols).fill(false));
    maze[1][1] = PATH; vis[1][1] = true;
    const stack = [[1,1]];
    const cell = Math.max(4, Math.floor(300 / Math.max(rows, cols)));
    canvas.width = cols*cell; canvas.height = rows*cell;
    const ctx = canvas.getContext('2d');
    const sleep = ms => new Promise(r => setTimeout(r, ms));
    const total = Math.floor(rows/2) * Math.floor(cols/2);
    let done = 0;

    function draw(cur, frontier) {
      ctx.fillStyle = '#2d2a24'; ctx.fillRect(0,0,canvas.width,canvas.height);
      ctx.fillStyle = '#faf9f6';
      for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++)
        if (maze[r][c] === PATH) ctx.fillRect(c*cell, r*cell, cell, cell);
      if (frontier) { ctx.fillStyle = '#fef3c7'; ctx.fillRect(frontier[1]*cell, frontier[0]*cell, cell, cell); }
      if (cur) { ctx.fillStyle = '#16a34a'; ctx.fillRect(cur[1]*cell, cur[0]*cell, cell, cell); }
    }

    while (stack.length && handle.running) {
      const [r, c] = stack[stack.length-1];
      const nb = [[-2,0],[2,0],[0,-2],[0,2]].map(([dr,dc])=>[r+dr,c+dc])
        .filter(([nr,nc]) => nr>=0&&nr<rows&&nc>=0&&nc<cols&&!vis[nr][nc]);
      if (nb.length) {
        const [nr,nc] = nb[Math.floor(Math.random()*nb.length)];
        maze[(r+nr)>>1][(c+nc)>>1] = PATH; maze[nr][nc] = PATH;
        vis[nr][nc] = true; stack.push([nr,nc]); done++;
        draw([nr,nc],[r,c]);
        if (handle.onProgress) handle.onProgress(done/total);
        await sleep(delay);
      } else stack.pop();
    }
    draw(null,null);
    return maze;
  }
}

window.MazeGenerator = MazeGenerator;
window.WALL = WALL;
window.PATH = PATH;

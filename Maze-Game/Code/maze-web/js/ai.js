// ai.js — Minimax + Alpha-Beta, A*, UCS, Monster Agent

class MinimaxAI {
  constructor(depth = 5) { this.depth = depth; this.nodesEvaluated = 0; this.pruned = 0; }

  getBestMove(state) {
    this.nodesEvaluated = 0; this.pruned = 0;
    const moves = this._moves(state.aiPos, state.maze);
    if (!moves.length) return null;
    let best = -Infinity, bestMove = moves[0], alpha = -Infinity, beta = Infinity;
    for (const move of moves) {
      const score = this._minimax(this._apply(state, move, 'ai'), this.depth-1, false, alpha, beta);
      if (score > best) { best = score; bestMove = move; }
      alpha = Math.max(alpha, best);
    }
    return { move: bestMove, score: best, nodes: this.nodesEvaluated, pruned: this.pruned };
  }

  _minimax(state, depth, isMax, alpha, beta) {
    this.nodesEvaluated++;
    if (depth === 0 || this._terminal(state)) return this._eval(state);
    const pos = isMax ? state.aiPos : state.humanPos;
    const moves = this._moves(pos, state.maze);
    if (!moves.length) return this._eval(state);
    if (isMax) {
      let v = -Infinity;
      for (const m of moves) {
        v = Math.max(v, this._minimax(this._apply(state, m, 'ai'), depth-1, false, alpha, beta));
        alpha = Math.max(alpha, v);
        if (beta <= alpha) { this.pruned++; break; }
      }
      return v;
    } else {
      let v = Infinity;
      for (const m of moves) {
        v = Math.min(v, this._minimax(this._apply(state, m, 'human'), depth-1, true, alpha, beta));
        beta = Math.min(beta, v);
        if (beta <= alpha) { this.pruned++; break; }
      }
      return v;
    }
  }

  _eval(state) {
    const diff = state.aiCoins - state.humanCoins;
    const dist = this._man(state.aiPos, state.exitPos);
    const mDist = this._man(state.aiPos, state.monsterPos);
    const danger = mDist < 4 ? (5 - mDist) * 3 : 0;
    let coinPx = 0;
    for (const c of state.coins) { const d = this._man(state.aiPos, c); if (d < 5) coinPx += (5-d); }
    return diff*10 - dist*0.5 - danger + coinPx*0.8;
  }

  _moves(pos, maze) {
    const [r,c] = pos;
    return [[-1,0],[1,0],[0,-1],[0,1]].filter(([dr,dc]) => maze[r+dr]?.[c+dc] === 0).map(([dr,dc]) => [r+dr,c+dc]);
  }

  _apply(state, newPos, who) {
    const next = { ...state, coins: [...state.coins], aiPos: state.aiPos, humanPos: state.humanPos };
    if (who==='ai') next.aiPos = newPos; else next.humanPos = newPos;
    const ci = next.coins.findIndex(([cr,cc]) => cr===newPos[0]&&cc===newPos[1]);
    if (ci !== -1) { next.coins = next.coins.filter((_,i)=>i!==ci); if(who==='ai') next.aiCoins++; else next.humanCoins++; }
    return next;
  }

  _terminal(state) { return state.coins.length === 0; }
  _man(a, b) { return Math.abs(a[0]-b[0]) + Math.abs(a[1]-b[1]); }
}

class MinHeap {
  constructor() { this.h = []; }
  _key(x) { return x.f !== undefined ? x.f : x.g; }
  push(item) {
    this.h.push(item); let i = this.h.length-1;
    while (i > 0) { const p = (i-1)>>1; if (this._key(this.h[p]) <= this._key(this.h[i])) break; [this.h[p],this.h[i]] = [this.h[i],this.h[p]]; i = p; }
  }
  pop() {
    const top = this.h[0], last = this.h.pop();
    if (this.h.length) {
      this.h[0] = last; let i = 0;
      while (true) {
        let s=i, l=2*i+1, r=2*i+2;
        if (l<this.h.length && this._key(this.h[l])<this._key(this.h[s])) s=l;
        if (r<this.h.length && this._key(this.h[r])<this._key(this.h[s])) s=r;
        if (s===i) break;
        [this.h[s],this.h[i]]=[this.h[i],this.h[s]]; i=s;
      }
    }
    return top;
  }
  isEmpty() { return this.h.length === 0; }
}

class AStarSearch {
  static findPath(maze, start, goal) {
    const rows = maze.length, cols = maze[0].length;
    const key = (r,c) => r*1000+c;
    const h = (r,c) => Math.abs(r-goal[0])+Math.abs(c-goal[1]);
    const open = new MinHeap(), gScore = new Map(), parent = new Map();
    gScore.set(key(...start), 0);
    open.push({ r: start[0], c: start[1], f: h(...start), g: 0 });
    let nodesExpanded = 0;
    while (!open.isEmpty()) {
      const { r, c, g } = open.pop(); nodesExpanded++;
      if (r===goal[0]&&c===goal[1]) {
        const path = []; let cur = key(r,c);
        while (cur !== undefined) { path.unshift(cur); cur = parent.get(cur); }
        return { path: path.map(k=>[Math.floor(k/1000),k%1000]), nodesExpanded };
      }
      for (const [dr,dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
        const nr=r+dr, nc=c+dc;
        if (nr<0||nr>=rows||nc<0||nc>=cols||maze[nr][nc]!==0) continue;
        const ng=g+1, nk=key(nr,nc);
        if (!gScore.has(nk)||ng<gScore.get(nk)) {
          gScore.set(nk,ng); parent.set(nk,key(r,c));
          open.push({ r:nr, c:nc, f:ng+h(nr,nc), g:ng });
        }
      }
    }
    return { path: [], nodesExpanded };
  }
}

class UCSSearch {
  static findPath(maze, start, goal) {
    const rows = maze.length, cols = maze[0].length;
    const key = (r,c) => r*1000+c;
    const open = new MinHeap(), cost = new Map(), parent = new Map();
    cost.set(key(...start), 0);
    open.push({ r: start[0], c: start[1], g: 0 });
    let nodesExpanded = 0;
    while (!open.isEmpty()) {
      const { r, c, g } = open.pop(); nodesExpanded++;
      if (r===goal[0]&&c===goal[1]) {
        const path = []; let cur = key(r,c);
        while (cur !== undefined) { path.unshift(cur); cur = parent.get(cur); }
        return { path: path.map(k=>[Math.floor(k/1000),k%1000]), nodesExpanded };
      }
      for (const [dr,dc] of [[-1,0],[1,0],[0,-1],[0,1]]) {
        const nr=r+dr, nc=c+dc;
        if (nr<0||nr>=rows||nc<0||nc>=cols||maze[nr][nc]!==0) continue;
        const ng=g+1, nk=key(nr,nc);
        if (!cost.has(nk)||ng<cost.get(nk)) {
          cost.set(nk,ng); parent.set(nk,key(r,c));
          open.push({ r:nr, c:nc, g:ng });
        }
      }
    }
    return { path: [], nodesExpanded };
  }
}

class MonsterAgent {
  constructor(useAStar = true) { this.useAStar = useAStar; }
  getNextMove(maze, monsterPos, humanPos, aiPos, humanScore, aiScore) {
    const target = humanScore >= aiScore ? humanPos : aiPos;
    const targetLabel = humanScore >= aiScore ? 'Human' : 'AI';
    const result = this.useAStar
      ? AStarSearch.findPath(maze, monsterPos, target)
      : UCSSearch.findPath(maze, monsterPos, target);
    const nextPos = result.path.length > 1 ? result.path[1] : monsterPos;
    return {
      nextPos, pathLength: result.path.length-1,
      nodesExpanded: result.nodesExpanded, target: targetLabel,
      distance: Math.abs(monsterPos[0]-target[0]) + Math.abs(monsterPos[1]-target[1])
    };
  }
}

window.MinimaxAI = MinimaxAI;
window.AStarSearch = AStarSearch;
window.UCSSearch = UCSSearch;
window.MonsterAgent = MonsterAgent;

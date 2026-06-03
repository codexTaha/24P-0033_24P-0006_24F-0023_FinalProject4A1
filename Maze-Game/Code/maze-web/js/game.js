// game.js — Full game loop

(function () {
  const UNLOCK_TURN = 15;
  let state = null, gameActive = false;

  // Light-theme game colors
  const C = {
    wall:       '#2d2a24',
    path:       '#faf9f6',
    pathGrid:   '#ede9df',
    human:      '#2563eb',
    ai:         '#16a34a',
    monster:    '#dc2626',
    coin:       '#ca8a04',
    exitLocked: '#7c3aed',
    exitOpen:   '#ea580c',
    humanGlow:  'rgba(37,99,235,0.15)',
    aiGlow:     'rgba(22,163,74,0.15)',
    monsterGlow:'rgba(220,38,38,0.15)',
  };

  function getCell(maze) {
    const canvas = document.getElementById('gameCanvas');
    const wrap = canvas.parentElement;
    const maxW = wrap.clientWidth - 4, maxH = wrap.clientHeight - 4;
    return Math.max(8, Math.floor(Math.min(maxW, maxH) / maze.length));
  }

  function initGame() {
    const algo = document.getElementById('mazeAlgo').value;
    const sz = parseInt(document.getElementById('gameSizeSlider').value);
    const size = sz % 2 === 0 ? sz+1 : sz;
    const monsterEvery = parseInt(document.getElementById('monsterSpeed').value);

    const gen = new MazeGenerator(size, size);
    const { maze } = gen.generate(algo);

    const humanPos  = [1, 1];
    const aiPos     = [size-2, size-2];
    const exitPos   = [size-2, 1];
    let mr = Math.floor(size/2), mc = Math.floor(size/2);
    outer: for (let r = mr; r < size-1; r++) for (let c = mc; c < size-1; c++)
      if (maze[r][c] === 0 && !(r===1&&c===1) && !(r===size-2&&c===size-2)) { mr=r; mc=c; break outer; }

    // Make sure exit is on a path
    let er = exitPos[0], ec = exitPos[1];
    if (maze[er][ec] !== 0) { ec = 1; for (let c=1;c<size-1;c++) { if(maze[er][c]===0){ec=c;break;} } }

    const csp = new CSPModule(3, Math.max(6, Math.floor(size*size/40)));
    const { coins } = csp.placeCoins(maze, [[1,1],[size-2,size-2],[mr,mc],[er,ec]]);

    state = {
      maze, size, monsterEvery,
      humanPos:  [1,1], aiPos:  [size-2,size-2],
      monsterPos: [mr,mc], exitPos: [er,ec],
      coins: coins.map(c=>[...c]),
      humanCoins: 0, aiCoins: 0,
      turn: 0, phase: 'human',
      exitUnlocked: false,
      gameOver: false,
      totalCoins: coins.length,
    };

    updateSidebar();
    hideOverlay();
    gameActive = true;
    log('Game started! Move with WASD or arrow keys.', 'system');
    log(`${coins.length} coins placed by CSP. Exit at (${er},${ec}) unlocks turn ${UNLOCK_TURN}.`, 'system');
    render();
  }

  // ── Turns ─────────────────────────────────────────────────────────────────
  function humanMove(dr, dc) {
    if (!gameActive || !state || state.phase !== 'human' || state.gameOver) return;
    const [r,c] = state.humanPos;
    const nr=r+dr, nc=c+dc;
    if (state.maze[nr]?.[nc] !== 0) return;
    state.humanPos = [nr,nc];
    collectCoin(nr,nc,'human');
    log(`You → (${nr},${nc})`, 'human');
    if (state.exitUnlocked && nr===state.exitPos[0] && nc===state.exitPos[1]) { endGame('human'); return; }
    if (nr===state.monsterPos[0] && nc===state.monsterPos[1]) { state.humanCoins=Math.max(0,state.humanCoins-2); log('Monster caught you! −2 coins','monster'); }
    render();
    state.phase = 'ai';
    setTimeout(doAI, 180);
  }

  function collectCoin(r, c, who) {
    const ci = state.coins.findIndex(([cr,cc]) => cr===r&&cc===c);
    if (ci !== -1) {
      state.coins.splice(ci,1);
      if (who==='human') { state.humanCoins++; log('You collected a coin! +1','human'); }
      else               { state.aiCoins++;    log('AI collected a coin! +1','ai'); }
    }
  }

  function doAI() {
    if (!state || state.gameOver) return;
    const ai = new MinimaxAI(5);
    const res = ai.getBestMove({
      maze: state.maze, aiPos: state.aiPos, humanPos: state.humanPos,
      monsterPos: state.monsterPos, exitPos: state.exitPos,
      coins: state.coins.map(c=>[...c]),
      aiCoins: state.aiCoins, humanCoins: state.humanCoins
    });
    if (res) {
      const [nr,nc] = res.move;
      state.aiPos = [nr,nc];
      collectCoin(nr,nc,'ai');
      log(`AI → (${nr},${nc}) | score:${res.score.toFixed(1)} nodes:${res.nodes}`, 'ai');
      if (state.exitUnlocked && nr===state.exitPos[0] && nc===state.exitPos[1]) { endGame('ai'); return; }
      if (nr===state.monsterPos[0] && nc===state.monsterPos[1]) { state.aiCoins=Math.max(0,state.aiCoins-2); log('Monster caught AI! −2 coins','monster'); }
      updateAISidebar(res);
    }
    state.phase = 'monster';
    setTimeout(doMonster, 280);
  }

  function doMonster() {
    if (!state || state.gameOver) return;
    state.turn++;
    if (!state.exitUnlocked && state.turn >= UNLOCK_TURN) {
      state.exitUnlocked = true;
      log('🔓 EXIT UNLOCKED! Reach it to win!', 'system');
      const bar = document.getElementById('exitStatusBar');
      if (bar) { bar.classList.add('unlocked'); bar.innerHTML = '<span>🔓</span><span>Exit is <strong>OPEN</strong>! Reach it to win!</span>'; }
    }
    if (state.turn % state.monsterEvery === 0) {
      const m = new MonsterAgent(true);
      const info = m.getNextMove(state.maze, state.monsterPos, state.humanPos, state.aiPos, state.humanCoins, state.aiCoins);
      state.monsterPos = info.nextPos;
      log(`Monster → (${info.nextPos[0]},${info.nextPos[1]}) chasing ${info.target}`, 'monster');
      updateMonsterSidebar(info);
      if (state.monsterPos[0]===state.humanPos[0]&&state.monsterPos[1]===state.humanPos[1]) {
        state.humanCoins=Math.max(0,state.humanCoins-2); log('Monster caught you! −2 coins','monster');
      }
      if (state.monsterPos[0]===state.aiPos[0]&&state.monsterPos[1]===state.aiPos[1]) {
        state.aiCoins=Math.max(0,state.aiCoins-2); log('Monster caught AI! −2 coins','monster');
      }
    }
    if (state.coins.length === 0 && !state.exitUnlocked) {
      const csp = new CSPModule(3, state.totalCoins);
      const { coins } = csp.placeCoins(state.maze, [state.humanPos, state.aiPos, state.monsterPos]);
      state.coins = coins.map(c=>[...c]);
      log('New coins placed by CSP!', 'system');
    }
    updateScoreboard();
    document.getElementById('remainCoins').textContent = state.coins.length;
    const coinTotal = state.totalCoins || 1;
    document.getElementById('coinBarFill').style.width = (state.coins.length/coinTotal*100)+'%';
    if (!state.exitUnlocked) document.getElementById('exitCountdown').textContent = Math.max(0, UNLOCK_TURN - state.turn);
    state.phase = 'human';
    render();
  }

  function endGame(winner) {
    state.gameOver = true; gameActive = false;
    const emojis = { human: '🏆', ai: '🤖' };
    const titles = { human: 'You Win!', ai: 'AI Wins!' };
    const subs = {
      human: `You escaped with ${state.humanCoins} coins. AI had ${state.aiCoins}.`,
      ai: `AI escaped with ${state.aiCoins} coins. You had ${state.humanCoins}.`
    };
    render();
    showOverlay(emojis[winner]||'🎮', titles[winner]||'Game Over', subs[winner]||'');
  }

  // ── Rendering ─────────────────────────────────────────────────────────────
  function render() {
    if (!state) return;
    const canvas = document.getElementById('gameCanvas');
    const cell = getCell(state.maze);
    const rows = state.maze.length, cols = state.maze[0].length;
    canvas.width = cols*cell; canvas.height = rows*cell;
    const ctx = canvas.getContext('2d');

    // Walls & paths
    for (let r=0;r<rows;r++) for (let c=0;c<cols;c++) {
      ctx.fillStyle = state.maze[r][c]===1 ? C.wall : C.path;
      ctx.fillRect(c*cell, r*cell, cell, cell);
    }
    // Subtle grid lines on paths
    ctx.strokeStyle = C.pathGrid; ctx.lineWidth = 0.4;
    for (let r=0;r<rows;r++) for (let c=0;c<cols;c++)
      if (state.maze[r][c]===0) ctx.strokeRect(c*cell+0.5, r*cell+0.5, cell-1, cell-1);

    // Exit
    const [er,ec] = state.exitPos;
    ctx.fillStyle = state.exitUnlocked ? C.exitOpen : C.exitLocked;
    roundRect(ctx, ec*cell+1, er*cell+1, cell-2, cell-2, 2);

    // Coins
    for (const [cr,cc] of state.coins) {
      ctx.fillStyle = C.coin;
      ctx.beginPath();
      ctx.arc(cc*cell+cell/2, cr*cell+cell/2, cell*0.26, 0, Math.PI*2);
      ctx.fill();
      // coin shine
      ctx.fillStyle = 'rgba(255,255,255,0.4)';
      ctx.beginPath();
      ctx.arc(cc*cell+cell*0.38, cr*cell+cell*0.38, cell*0.1, 0, Math.PI*2);
      ctx.fill();
    }

    // Agents with glow
    drawAgent(ctx, state.humanPos,  C.human,   C.humanGlow,   cell, 'H');
    drawAgent(ctx, state.aiPos,     C.ai,      C.aiGlow,      cell, 'A');
    drawAgent(ctx, state.monsterPos,C.monster, C.monsterGlow, cell, 'M');
  }

  function drawAgent(ctx, pos, color, glow, cell, label) {
    const [r,c] = pos;
    const x = c*cell+cell/2, y = r*cell+cell/2, rad = cell*0.36;
    // Glow
    ctx.fillStyle = glow;
    ctx.beginPath(); ctx.arc(x,y,rad+cell*0.3,0,Math.PI*2); ctx.fill();
    // Circle
    ctx.fillStyle = color;
    ctx.beginPath(); ctx.arc(x,y,rad,0,Math.PI*2); ctx.fill();
    // Highlight
    ctx.fillStyle = 'rgba(255,255,255,0.25)';
    ctx.beginPath(); ctx.arc(x-rad*0.25,y-rad*0.25,rad*0.4,0,Math.PI*2); ctx.fill();
    // Label
    if (cell >= 14) {
      ctx.fillStyle = '#fff';
      ctx.font = `600 ${Math.floor(cell*0.33)}px DM Sans, sans-serif`;
      ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(label, x, y+0.5);
    }
  }

  function roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x+r,y); ctx.lineTo(x+w-r,y); ctx.arcTo(x+w,y,x+w,y+r,r);
    ctx.lineTo(x+w,y+h-r); ctx.arcTo(x+w,y+h,x+w-r,y+h,r);
    ctx.lineTo(x+r,y+h); ctx.arcTo(x,y+h,x,y+h-r,r);
    ctx.lineTo(x,y+r); ctx.arcTo(x,y,x+r,y,r);
    ctx.closePath(); ctx.fill();
  }

  // ── Sidebar updates ───────────────────────────────────────────────────────
  function updateSidebar() {
    document.getElementById('totalCoins').textContent = state.totalCoins;
    document.getElementById('remainCoins').textContent = state.coins.length;
    document.getElementById('mmDepth').textContent = 5;
    updateScoreboard();
  }

  function updateScoreboard() {
    document.getElementById('humanScore').textContent = state.humanCoins;
    document.getElementById('aiScore').textContent    = state.aiCoins;
    document.getElementById('turnNum').textContent    = state.turn;
  }

  function updateAISidebar(res) {
    document.getElementById('mmNodes').textContent    = res.nodes;
    document.getElementById('mmPruned').textContent   = res.pruned;
    document.getElementById('mmBestMove').textContent = res.move ? `(${res.move[0]},${res.move[1]})` : '—';
    document.getElementById('mmScore').textContent    = res.score.toFixed(1);
  }

  function updateMonsterSidebar(info) {
    document.getElementById('monsterTarget').textContent = info.target;
    document.getElementById('monsterPath').textContent   = info.pathLength;
    document.getElementById('monsterDist').textContent   = info.distance;
  }

  function log(msg, type='system') {
    const el = document.getElementById('gameLog');
    const div = document.createElement('div');
    div.className = 'log-line ' + type;
    div.textContent = `[T${state?.turn??0}] ${msg}`;
    el.appendChild(div);
    el.scrollTop = el.scrollHeight;
    while (el.children.length > 40) el.removeChild(el.firstChild);
  }

  function showOverlay(emoji, title, sub) {
    document.getElementById('overlayEmoji').textContent = emoji;
    document.getElementById('overlayTitle').textContent = title;
    document.getElementById('overlaySub').textContent   = sub;
    document.getElementById('gameOverlay').classList.remove('hidden');
  }
  function hideOverlay() { document.getElementById('gameOverlay').classList.add('hidden'); }

  // ── Input ─────────────────────────────────────────────────────────────────
  const DIRS = {
    ArrowUp:[-1,0],ArrowDown:[1,0],ArrowLeft:[0,-1],ArrowRight:[0,1],
    w:[-1,0],s:[1,0],a:[0,-1],d:[0,1],W:[-1,0],S:[1,0],A:[0,-1],D:[0,1]
  };
  document.addEventListener('keydown', e => {
    const d = DIRS[e.key]; if (d) { e.preventDefault(); humanMove(...d); }
  });

  document.getElementById('newGameBtn').addEventListener('click', initGame);
  document.getElementById('overlayBtn').addEventListener('click', initGame);
  document.getElementById('gameSizeSlider').addEventListener('input', function () {
    document.getElementById('gameSizeVal').textContent = this.value;
  });

  showOverlay('🎮', 'Ready to Play?', 'Configure settings and start a new game');
})();

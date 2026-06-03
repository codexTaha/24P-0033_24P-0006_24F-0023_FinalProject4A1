// generator-page.js

(function () {
  let currentAlgo = 'all';
  let animHandle = { running: false, onProgress: null };
  let animating = false;
  let lastMazes = {};

  const LABELS = {
    dfs: 'DFS — Recursive Backtracking',
    bfs: 'BFS — Layer by Layer',
    prims: "Prim's — Graph-Based"
  };

  function getSize() {
    const v = parseInt(document.getElementById('sizeSlider').value);
    return v % 2 === 0 ? v+1 : v;
  }

  function setProgress(p) {
    const el = document.getElementById('progressBar');
    el.style.width = (p * 100) + '%';
    if (p >= 1) setTimeout(() => el.style.width = '0%', 600);
  }

  function getAlgos() {
    return currentAlgo === 'all' ? ['dfs','bfs','prims'] : [currentAlgo];
  }

  function renderMazes() {
    stopAnim();
    const size = getSize();
    const algos = getAlgos();
    const section = document.getElementById('mazeSection');
    section.innerHTML = '';
    lastMazes = {};

    for (const algo of algos) {
      const gen = new MazeGenerator(size, size);
      const { maze, timeMs } = gen.generate(algo);
      lastMazes[algo] = maze;

      const panel = document.createElement('div');
      panel.className = 'maze-panel';
      panel.innerHTML = `
        <div class="maze-panel-header">
          <span class="maze-panel-name">${LABELS[algo]}</span>
          <span class="maze-panel-time">${timeMs}ms</span>
        </div>`;
      const canvas = document.createElement('canvas');
      canvas.className = 'maze-canvas-el';
      panel.appendChild(canvas);
      section.appendChild(panel);
      MazeGenerator.draw(canvas, maze);
    }

    updateStats(algos, size);
    setProgress(1);
  }

  function updateStats(algos, size) {
    const kpiRow = document.getElementById('kpiRow');
    const tbody  = document.getElementById('compareBody');
    kpiRow.innerHTML = '';
    tbody.innerHTML  = '';

    const results = algos.map(algo => ({
      algo, ...MazeGenerator.analyze(lastMazes[algo])
    }));

    // KPI cards from first algo
    const m = results[0];
    const kpis = [
      { label: 'Dead Ends',     val: m.dead,      sub: m.algo.toUpperCase() },
      { label: 'Branch Factor', val: m.branching,  sub: 'branches / path cells' },
      { label: 'Longest Path',  val: m.longest,    sub: 'cells' },
      { label: 'Path Cells',    val: m.pathCount,  sub: `in ${size}×${size} grid` },
    ];
    kpiRow.innerHTML = kpis.map(k => `
      <div class="kpi-card">
        <div class="kpi-label">${k.label}</div>
        <div class="kpi-val">${k.val}</div>
        <div class="kpi-sub">${k.sub}</div>
      </div>`).join('');

    // Compare table
    const maxDead = Math.max(...results.map(r => r.dead));
    const maxPath = Math.max(...results.map(r => r.longest));
    tbody.innerHTML = results.map(r => `
      <tr>
        <td><strong>${r.algo === 'prims' ? "Prim's" : r.algo.toUpperCase()}</strong></td>
        <td class="${r.dead === maxDead ? 'cell-best' : ''}">${r.dead}</td>
        <td>${r.branching}</td>
        <td class="${r.longest === maxPath ? 'cell-best' : ''}">${r.longest}</td>
        <td>${r.pathCount}</td>
        <td>${LABELS[r.algo].split('—')[0].trim()}</td>
      </tr>`).join('');
  }

  async function runAnim() {
    if (animating) { stopAnim(); return; }
    animating = true; animHandle.running = true;
    const btn = document.getElementById('animateBtn');
    btn.classList.add('active-stop');
    document.getElementById('animBtnLabel').textContent = '■ Stop';

    const size = getSize();
    const algos = getAlgos();
    const section = document.getElementById('mazeSection');
    section.innerHTML = '';

    for (const algo of algos) {
      if (!animHandle.running) break;
      const panel = document.createElement('div');
      panel.className = 'maze-panel';
      panel.innerHTML = `
        <div class="maze-panel-header">
          <span class="maze-panel-name">${LABELS[algo]}</span>
          <span class="maze-panel-time" id="pct_${algo}">0%</span>
        </div>`;
      const canvas = document.createElement('canvas');
      canvas.className = 'maze-canvas-el';
      panel.appendChild(canvas);
      section.appendChild(panel);

      animHandle.onProgress = (p) => {
        const el = document.getElementById('pct_'+algo);
        if (el) el.textContent = Math.round(p*100) + '%';
        setProgress(p);
      };

      const maze = await MazeGenerator.animateDFS(canvas, size, size, animHandle, 10);
      if (maze) lastMazes[algo] = maze;
    }

    animating = false; animHandle.running = false;
    btn.classList.remove('active-stop');
    document.getElementById('animBtnLabel').textContent = '▶ Animate';
    setProgress(1);
  }

  function stopAnim() {
    animHandle.running = false; animating = false;
    const btn = document.getElementById('animateBtn');
    btn.classList.remove('active-stop');
    document.getElementById('animBtnLabel').textContent = '▶ Animate';
  }

  function drawHero() {
    const canvas = document.getElementById('heroCanvas');
    if (!canvas) return;
    const gen = new MazeGenerator(19,19);
    const { maze } = gen.generate('dfs');
    MazeGenerator.draw(canvas, maze, { cellSize: 11 });
  }

  // Events
  document.getElementById('generateBtn').addEventListener('click', renderMazes);
  document.getElementById('animateBtn').addEventListener('click', runAnim);

  document.getElementById('sizeSlider').addEventListener('input', function () {
    document.getElementById('sizeLabel').textContent = this.value + '×' + this.value;
  });

  document.getElementById('algoGroup').addEventListener('click', e => {
    const btn = e.target.closest('.pill');
    if (!btn) return;
    document.querySelectorAll('.pill').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentAlgo = btn.dataset.algo;
  });

  drawHero();
  renderMazes();
})();

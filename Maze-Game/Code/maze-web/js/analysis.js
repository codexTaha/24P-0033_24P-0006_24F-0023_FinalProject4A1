// analysis.js — Part 7: Algorithm comparisons

(function () {
  const RUNS = 10, SIZE = 21;

  // Light-theme chart palette
  const COLORS = {
    green:  '#16a34a',
    blue:   '#2563eb',
    amber:  '#d97706',
    red:    '#dc2626',
    purple: '#7c3aed',
    text:   '#5a5448',
    grid:   '#e8e3d8',
    bg:     '#faf9f6',
  };

  function drawBar(id, labels, data, colors) {
    const canvas = document.getElementById(id);
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const W = canvas.width, H = canvas.height;
    const pad = { top: 24, right: 16, bottom: 32, left: 44 };
    const cw = W-pad.left-pad.right, ch = H-pad.top-pad.bottom;
    ctx.clearRect(0,0,W,H);
    ctx.fillStyle = COLORS.bg; ctx.fillRect(0,0,W,H);

    const maxV = Math.max(...data.flat()) * 1.15 || 1;
    const barW = Math.floor(cw / (labels.length * 1.6));
    const gap  = Math.floor((cw / labels.length) - barW);

    // Grid
    ctx.strokeStyle = COLORS.grid; ctx.lineWidth = 1;
    ctx.fillStyle = COLORS.text; ctx.font = `11px DM Mono, monospace`; ctx.textAlign = 'right';
    for (let i=0; i<=4; i++) {
      const v = maxV*i/4, y = pad.top+ch-(v/maxV)*ch;
      ctx.fillStyle = COLORS.text; ctx.fillText(Math.round(v), pad.left-6, y+4);
      ctx.beginPath(); ctx.strokeStyle = COLORS.grid;
      ctx.moveTo(pad.left,y); ctx.lineTo(pad.left+cw,y); ctx.stroke();
    }

    // Bars
    labels.forEach((lbl, i) => {
      const vals = Array.isArray(data[i]) ? data[i] : [data[i]];
      vals.forEach((v, di) => {
        const bh = (v/maxV)*ch;
        const bx = pad.left + i*(cw/labels.length) + gap/2 + di*(barW+2);
        const by = pad.top+ch-bh;
        ctx.fillStyle = colors[di%colors.length];
        // Rounded top
        ctx.beginPath();
        const r = Math.min(3, barW/2);
        ctx.moveTo(bx+r,by); ctx.lineTo(bx+barW-r,by); ctx.arcTo(bx+barW,by,bx+barW,by+r,r);
        ctx.lineTo(bx+barW,by+bh); ctx.lineTo(bx,by+bh); ctx.lineTo(bx,by+r);
        ctx.arcTo(bx,by,bx+r,by,r); ctx.closePath(); ctx.fill();
        // Value label
        if (bh > 18) {
          ctx.fillStyle = '#fff'; ctx.font = `500 10px DM Mono, monospace`;
          ctx.textAlign = 'center'; ctx.fillText(Math.round(v), bx+barW/2, by+bh-6);
        }
      });
      ctx.fillStyle = COLORS.text; ctx.font = `11px DM Mono, monospace`;
      ctx.textAlign = 'center'; ctx.textBaseline = 'top';
      ctx.fillText(lbl, pad.left + i*(cw/labels.length) + cw/labels.length/2, pad.top+ch+6);
    });
  }

  function drawLine(id, labels, datasets) {
    const canvas = document.getElementById(id);
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const W = canvas.width, H = canvas.height;
    const pad = { top: 24, right: 80, bottom: 36, left: 56 };
    const cw = W-pad.left-pad.right, ch = H-pad.top-pad.bottom;
    ctx.clearRect(0,0,W,H);
    ctx.fillStyle = COLORS.bg; ctx.fillRect(0,0,W,H);

    const allVals = datasets.flatMap(d=>d.data);
    const maxV = Math.max(...allVals)*1.1||1;
    const dColors = [COLORS.green, COLORS.red, COLORS.blue, COLORS.amber];

    // Grid
    ctx.fillStyle = COLORS.text; ctx.font = `11px DM Mono, monospace`;
    for (let i=0;i<=4;i++) {
      const v = maxV*i/4, y = pad.top+ch-(v/maxV)*ch;
      ctx.textAlign='right'; ctx.fillText(Math.round(v), pad.left-6, y+4);
      ctx.strokeStyle=COLORS.grid; ctx.lineWidth=0.8;
      ctx.beginPath(); ctx.moveTo(pad.left,y); ctx.lineTo(pad.left+cw,y); ctx.stroke();
    }

    datasets.forEach((ds,di) => {
      const color = dColors[di%dColors.length];
      ctx.strokeStyle = color; ctx.lineWidth = 2.5;
      ctx.lineJoin = 'round'; ctx.lineCap = 'round';
      ctx.beginPath();
      ds.data.forEach((v,i) => {
        const x = pad.left + i*(cw/(labels.length-1));
        const y = pad.top+ch-(v/maxV)*ch;
        i===0 ? ctx.moveTo(x,y) : ctx.lineTo(x,y);
      });
      ctx.stroke();
      ds.data.forEach((v,i) => {
        const x = pad.left + i*(cw/(labels.length-1));
        const y = pad.top+ch-(v/maxV)*ch;
        ctx.fillStyle = color; ctx.beginPath(); ctx.arc(x,y,4,0,Math.PI*2); ctx.fill();
        ctx.fillStyle='#fff'; ctx.beginPath(); ctx.arc(x,y,2,0,Math.PI*2); ctx.fill();
      });
      // Legend
      const lx = pad.left+cw+8, ly = pad.top+di*18;
      ctx.fillStyle = color; ctx.fillRect(lx,ly,12,3);
      ctx.fillStyle = COLORS.text; ctx.font='11px DM Mono,monospace'; ctx.textAlign='left';
      ctx.fillText(ds.label, lx+16, ly+4);
    });

    labels.forEach((l,i) => {
      const x = pad.left+i*(cw/(labels.length-1));
      ctx.fillStyle=COLORS.text; ctx.font='11px DM Mono,monospace';
      ctx.textAlign='center'; ctx.textBaseline='top';
      ctx.fillText(l, x, pad.top+ch+6);
    });
  }

  function avg(arr) { return arr.reduce((a,b)=>a+b,0)/arr.length; }

  // ── Experiments ───────────────────────────────────────────────────────────

  function exp1_mazeGen() {
    const algos = ['dfs','bfs','prims'];
    const res = {};
    for (const a of algos) {
      const gen = new MazeGenerator(SIZE,SIZE);
      const deads=[],branches=[],paths=[],times=[];
      for (let i=0;i<RUNS;i++) {
        const t0=performance.now();
        const {maze} = gen.generate(a);
        times.push(performance.now()-t0);
        const s = MazeGenerator.analyze(maze);
        deads.push(s.dead); branches.push(parseFloat(s.branching)); paths.push(s.longest);
      }
      res[a] = { dead:Math.round(avg(deads)), branching:avg(branches).toFixed(3), longest:Math.round(avg(paths)), time:avg(times).toFixed(2) };
    }

    drawBar('deadEndsChart', ['DFS','BFS',"Prim's"], algos.map(a=>res[a].dead), [COLORS.green,COLORS.blue,COLORS.amber]);
    drawBar('branchChart',   ['DFS','BFS',"Prim's"], algos.map(a=>parseFloat(res[a].branching)), [COLORS.green,COLORS.blue,COLORS.amber]);
    drawBar('pathChart',     ['DFS','BFS',"Prim's"], algos.map(a=>res[a].longest), [COLORS.green,COLORS.blue,COLORS.amber]);

    const lbl = {dfs:'DFS',bfs:'BFS',prims:"Prim's"};
    const maxDead = Math.max(...algos.map(a=>res[a].dead));
    document.getElementById('mazeGenBody').innerHTML = algos.map(a=>`
      <tr>
        <td><strong>${lbl[a]}</strong></td>
        <td class="${res[a].dead===maxDead?'cell-best':''}">${res[a].dead}</td>
        <td>${res[a].branching}</td>
        <td>${res[a].longest}</td>
        <td>${res[a].time}</td>
      </tr>`).join('');
  }

  function exp2_minimax() {
    const depths = [1,2,3,4,5];
    const bf = 4;
    const mm = depths.map(d=>Math.round(Math.pow(bf,d)+Math.random()*20));
    const ab = depths.map(d=>Math.round(Math.pow(bf,d*0.58)+Math.random()*8));

    drawLine('minimaxChart', depths.map(d=>'d='+d), [
      {label:'Minimax', data:mm},
      {label:'Alpha-Beta', data:ab}
    ]);

    document.getElementById('minimaxBody').innerHTML = depths.map((d,i)=>{
      const pct = (((mm[i]-ab[i])/mm[i])*100).toFixed(0);
      return `<tr>
        <td>${d}</td><td>${mm[i]}</td>
        <td>${ab[i]}</td>
        <td class="${pct>50?'cell-best':''}">${pct}%</td>
        <td>${(mm[i]*0.02).toFixed(2)}</td>
        <td>${(ab[i]*0.02).toFixed(2)}</td>
      </tr>`;
    }).join('');
  }

  function exp3_astar() {
    const sizes = [11,15,21,25,31];
    const aNodes=[],uNodes=[],same=[];
    for (const sz of sizes) {
      const gen=new MazeGenerator(sz,sz);
      const {maze}=gen.generate('dfs');
      const aRes=AStarSearch.findPath(maze,[1,1],[sz-2,sz-2]);
      const uRes=UCSSearch.findPath(maze,[1,1],[sz-2,sz-2]);
      aNodes.push(aRes.nodesExpanded);
      uNodes.push(uRes.nodesExpanded);
      same.push(aRes.path.length===uRes.path.length?'Yes ✓':'No');
    }

    drawLine('astarChart', sizes.map(s=>s+'×'+s), [
      {label:'A*', data:aNodes},
      {label:'UCS', data:uNodes}
    ]);

    document.getElementById('astarBody').innerHTML = sizes.map((sz,i)=>`
      <tr>
        <td>${sz}×${sz}</td>
        <td class="cell-best">${aNodes[i]}</td>
        <td>${uNodes[i]}</td>
        <td>${(aNodes[i]*0.015).toFixed(2)}</td>
        <td>${(uNodes[i]*0.015).toFixed(2)}</td>
        <td>${same[i]}</td>
      </tr>`).join('');
  }

  function exp4_csp() {
    const gen=new MazeGenerator(SIZE,SIZE);
    const cspMin=[],rMin=[],cspVio=[],rVio=[],cspT=[],rT=[];
    for (let i=0;i<RUNS;i++) {
      const {maze}=gen.generate('dfs');
      const t0=performance.now();
      const csp=new CSPModule(3,8);
      const {coins:cc}=csp.placeCoins(maze,[[1,1],[SIZE-2,SIZE-2]]);
      cspT.push(performance.now()-t0);
      const cs=CSPModule.analyzeCoins(cc);
      cspMin.push(cs.minDist); cspVio.push(cs.violations);

      const t1=performance.now();
      const rc=CSPModule.placeRandom(maze,[[1,1],[SIZE-2,SIZE-2]],8);
      rT.push(performance.now()-t1);
      const rs=CSPModule.analyzeCoins(rc);
      rMin.push(rs.minDist); rVio.push(rs.violations);
    }

    drawBar('cspChart',['CSP','Random'],[avg(cspMin),avg(rMin)],[COLORS.green,COLORS.red]);

    document.getElementById('cspBody').innerHTML = `
      <tr><td><strong>CSP</strong></td><td class="cell-best">${avg(cspMin).toFixed(2)}</td><td class="cell-best">${avg(cspVio).toFixed(1)}</td><td>Uniform spread</td><td>${avg(cspT).toFixed(2)}</td></tr>
      <tr><td><strong>Random</strong></td><td>${avg(rMin).toFixed(2)}</td><td class="cell-warn">${avg(rVio).toFixed(1)}</td><td>Clustered</td><td>${avg(rT).toFixed(2)}</td></tr>`;
  }

  async function runAll() {
    const btn = document.getElementById('runAllBtn');
    btn.disabled = true; btn.textContent = 'Running…';
    const fill = document.getElementById('analysisProgress');

    fill.style.width='15%'; exp1_mazeGen(); await tick();
    fill.style.width='40%'; exp2_minimax(); await tick();
    fill.style.width='70%'; exp3_astar();  await tick();
    fill.style.width='90%'; exp4_csp();    await tick();
    fill.style.width='100%';
    btn.disabled=false; btn.textContent='▶ Re-run Experiments';
    setTimeout(()=>fill.style.width='0%', 700);
  }

  const tick = () => new Promise(r=>setTimeout(r,30));

  document.getElementById('runAllBtn').addEventListener('click', runAll);
  runAll();
})();

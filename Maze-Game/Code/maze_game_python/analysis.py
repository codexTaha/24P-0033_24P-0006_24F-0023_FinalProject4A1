from __future__ import annotations
import threading
import time
import statistics
import random

try:
    import tkinter as tk
    from tkinter import ttk
    _TKINTER = True
except ImportError:
    _TKINTER = False

from maze_generator import MazeGenerator
from ai_player import MinimaxAI
from monster_agent import AStarSearch, UCSSearch
from csp_module import CSPModule


RUNS = 8
SIZE = 21


def exp1_maze_gen() -> dict:
    results = {}
    for algo in ('dfs', 'bfs', 'prims'):
        gen = MazeGenerator(SIZE, SIZE)
        dead_ends, branching, longest, times = [], [], [], []
        for _ in range(RUNS):
            t0 = time.perf_counter()
            maze = gen.generate(algo)['maze']
            times.append((time.perf_counter() - t0) * 1000)
            stats = MazeGenerator.analyze(maze)
            dead_ends.append(stats['dead_ends'])
            branching.append(stats['branching_factor'])
            longest.append(stats['longest_path'])
        results[algo] = {
            'dead_ends': round(statistics.mean(dead_ends)),
            'branching': round(statistics.mean(branching), 4),
            'longest': round(statistics.mean(longest)),
            'time_ms': round(statistics.mean(times), 2),
        }
    return results


def _count_minimax_nodes_no_pruning(ai: MinimaxAI, state: dict) -> int:
    from ai_player import GameNode

    node = GameNode(
        maze=state['maze'],
        ai_pos=tuple(state['ai_pos']),
        human_pos=tuple(state['human_pos']),
        monster_pos=tuple(state['monster_pos']),
        exit_pos=tuple(state['exit_pos']),
        coins=frozenset(map(tuple, state['coins'])),
        ai_coins=state['ai_coins'],
        human_coins=state['human_coins'],
    )

    count = [0]

    def minimax_no_prune(n, depth, is_max):
        count[0] += 1
        if depth == 0 or ai._is_terminal(n):
            return ai._evaluate(n)
        pos = n.ai_pos if is_max else n.human_pos
        moves = ai._legal_moves(pos, n.maze)
        if not moves:
            return ai._evaluate(n)
        who = 'ai' if is_max else 'human'
        if is_max:
            return max(minimax_no_prune(ai._apply(n, m, who), depth - 1, False) for m in moves)
        else:
            return min(minimax_no_prune(ai._apply(n, m, who), depth - 1, True) for m in moves)

    moves = ai._legal_moves(node.ai_pos, node.maze)
    for m in moves:
        minimax_no_prune(ai._apply(node, m, 'ai'), ai.depth - 1, False)

    return count[0]


def _make_test_state(maze: list, size: int) -> dict:
    return {
        'maze': maze,
        'ai_pos': [size - 2, size - 2],
        'human_pos': [1, 1],
        'monster_pos': [size // 2, size // 2],
        'exit_pos': [size - 2, 1],
        'coins': [[3, 3], [5, 7], [9, 5], [7, 11], [13, 9]],
        'ai_coins': 0,
        'human_coins': 0,
    }


def exp2_minimax_vs_alphabeta() -> dict:
    gen = MazeGenerator(SIZE, SIZE)
    maze = gen.generate('prims')['maze']
    state = _make_test_state(maze, SIZE)

    results = {}
    for depth in range(1, 6):
        # With alpha-beta pruning (real count)
        ai_ab = MinimaxAI(depth=depth)
        ai_ab.get_best_move(state)
        ab_nodes = ai_ab.nodes_evaluated
        ab_pruned = ai_ab.nodes_pruned

        # Without pruning (real count via recursive traversal)
        ai_mm = MinimaxAI(depth=depth)
        mm_nodes = _count_minimax_nodes_no_pruning(ai_mm, state)

        pruning_pct = round((1 - ab_nodes / max(mm_nodes, 1)) * 100, 1)
        results[depth] = {
            'mm_nodes': mm_nodes,
            'ab_nodes': ab_nodes,
            'ab_pruned': ab_pruned,
            'pruning_pct': max(0.0, pruning_pct),
        }
    return results


def exp3_astar_vs_ucs() -> dict:
    sizes = [11, 15, 21, 25, 31]
    results = {}
    for sz in sizes:
        sz = sz if sz % 2 == 1 else sz + 1
        gen = MazeGenerator(sz, sz)
        maze = gen.generate('dfs')['maze']
        start = (1, 1)
        goal = (sz - 2, sz - 2)

        a_res = AStarSearch.find_path(maze, start, goal)
        u_res = UCSSearch.find_path(maze, start, goal)

        same_length = len(a_res['path']) == len(u_res['path'])
        results[sz] = {
            'astar_nodes': a_res['nodes_expanded'],
            'ucs_nodes': u_res['nodes_expanded'],
            'path_len': len(a_res['path']),
            'same_optimal': same_length,
        }
    return results


def exp4_csp_vs_random() -> dict:
    gen = MazeGenerator(SIZE, SIZE)
    csp_min, csp_vio, csp_avg, csp_times = [], [], [], []
    rnd_min, rnd_vio, rnd_avg, rnd_times = [], [], [], []

    for _ in range(RUNS):
        maze = gen.generate('dfs')['maze']
        occupied = [[1, 1], [SIZE - 2, SIZE - 2]]

        t0 = time.perf_counter()
        csp = CSPModule(min_distance=3, num_coins=8)
        res = csp.place_coins(maze, occupied)
        csp_times.append((time.perf_counter() - t0) * 1000)
        cs = CSPModule.analyze_coins(res['coins'])
        csp_min.append(cs['min_dist'])
        csp_vio.append(cs['violations'])
        csp_avg.append(cs['avg_dist'])

        t0 = time.perf_counter()
        rnd = CSPModule.place_random(maze, occupied, num_coins=8)
        rnd_times.append((time.perf_counter() - t0) * 1000)
        rs = CSPModule.analyze_coins(rnd)
        rnd_min.append(rs['min_dist'])
        rnd_vio.append(rs['violations'])
        rnd_avg.append(rs['avg_dist'])

    def avg(lst): return round(statistics.mean(lst), 2) if lst else 0

    return {
        'csp': {
            'min_dist': avg(csp_min),
            'violations': avg(csp_vio),
            'avg_dist': avg(csp_avg),
            'time_ms': avg(csp_times),
        },
        'random': {
            'min_dist': avg(rnd_min),
            'violations': avg(rnd_vio),
            'avg_dist': avg(rnd_avg),
            'time_ms': avg(rnd_times),
        },
    }



class AnalysisWindow:
    def __init__(self, parent):
        self.win = tk.Toplevel(parent)
        self.win.title("Part 7 — Algorithm Analysis")
        self.win.geometry("900x680")
        self.win.configure(bg='#f8f7f4')
        self._build()

    def _build(self):
        top = tk.Frame(self.win, bg='#f8f7f4')
        top.pack(fill='x', padx=16, pady=8)
        tk.Label(top, text="Algorithm Analysis — All 4 Experiments",
                 font=('Segoe UI', 14, 'bold'), fg='#1f1e1b', bg='#f8f7f4').pack(side='left')

        self.run_btn = tk.Button(
            top, text="▶ Run Experiments",
            command=self._run, bg='#2563eb', fg='white',
            font=('Segoe UI', 10, 'bold'), relief='flat', padx=12, pady=4,
        )
        self.run_btn.pack(side='right')

        self.progress = ttk.Progressbar(self.win, mode='determinate', maximum=100)
        self.progress.pack(fill='x', padx=16, pady=(0, 8))

        nb = ttk.Notebook(self.win)
        nb.pack(fill='both', expand=True, padx=8, pady=4)

        self.tab1 = self._make_tab(nb, "1. Maze Generation")
        self.tab2 = self._make_tab(nb, "2. Minimax vs Alpha-Beta")
        self.tab3 = self._make_tab(nb, "3. A* vs UCS")
        self.tab4 = self._make_tab(nb, "4. CSP vs Random")

        nb.add(self.tab1, text="Maze Gen")
        nb.add(self.tab2, text="Minimax")
        nb.add(self.tab3, text="Pathfinding")
        nb.add(self.tab4, text="CSP Coins")

    def _make_tab(self, parent, title: str):
        f = tk.Frame(parent, bg='white')
        tk.Label(f, text=title, font=('Segoe UI', 12, 'bold'),
                 fg='#1f1e1b', bg='white').pack(anchor='w', padx=12, pady=(10, 4))
        return f

    def _run(self):
        self.run_btn.config(state='disabled', text='Running…')
        self.progress['value'] = 0
        threading.Thread(target=self._run_thread, daemon=True).start()

    def _run_thread(self):
        try:
            self.win.after(0, lambda: self._set_progress(10))
            r1 = exp1_maze_gen()
            self.win.after(0, lambda: self._show_maze_gen(r1))

            self.win.after(0, lambda: self._set_progress(35))
            r2 = exp2_minimax_vs_alphabeta()
            self.win.after(0, lambda: self._show_minimax(r2))

            self.win.after(0, lambda: self._set_progress(65))
            r3 = exp3_astar_vs_ucs()
            self.win.after(0, lambda: self._show_astar(r3))

            self.win.after(0, lambda: self._set_progress(85))
            r4 = exp4_csp_vs_random()
            self.win.after(0, lambda: self._show_csp(r4))

            self.win.after(0, lambda: self._set_progress(100))
        finally:
            self.win.after(200, lambda: (
                self.run_btn.config(state='normal', text='▶ Re-run Experiments'),
                self._set_progress(0),
            ))

    def _set_progress(self, val: int):
        self.progress['value'] = val

    def _clear_tab(self, tab: tk.Frame):
        for w in tab.winfo_children():
            if isinstance(w, tk.Label) and w.cget('font').startswith(('Segoe UI', 12)):
                continue
            w.destroy()


    def _table(self, parent: tk.Frame, headers: list, rows: list,
               best_cols: dict = None):
        frame = tk.Frame(parent, bg='white')
        frame.pack(fill='x', padx=12, pady=6)

        col_widths = [max(len(h), max((len(str(r[i])) for r in rows), default=0)) + 2
                      for i, h in enumerate(headers)]

        def cell(parent, text, bold=False, fg='#1f1e1b', bg='white'):
            tk.Label(parent, text=text, font=('Consolas', 9, 'bold' if bold else 'normal'),
                     fg=fg, bg=bg, relief='flat', padx=6, pady=3).pack(side='left')

        # Header row
        hrow = tk.Frame(frame, bg='#e8e3d8')
        hrow.pack(fill='x')
        for h in headers:
            cell(hrow, h.center(14), bold=True, bg='#e8e3d8', fg='#1f1e1b')
        tk.Frame(frame, height=1, bg='#ccc').pack(fill='x')

        # Find best values
        best_vals = {}
        if best_cols:
            for ci, mode in best_cols.items():
                vals = []
                for row in rows:
                    try:
                        vals.append(float(str(row[ci]).replace('%', '')))
                    except ValueError:
                        pass
                if vals:
                    best_vals[ci] = min(vals) if mode == 'min' else max(vals)

        for ri, row in enumerate(rows):
            bg = '#fafaf8' if ri % 2 == 0 else 'white'
            rframe = tk.Frame(frame, bg=bg)
            rframe.pack(fill='x')
            for ci, val in enumerate(row):
                is_best = False
                if ci in best_vals:
                    try:
                        is_best = float(str(val).replace('%', '')) == best_vals[ci]
                    except ValueError:
                        pass
                fg = '#16a34a' if is_best else '#1f1e1b'
                cell(rframe, str(val).center(14), fg=fg, bg=bg, bold=is_best)

    def _text_block(self, parent: tk.Frame, text: str):
        tk.Label(parent, text=text, font=('Segoe UI', 9), fg='#6b7280', bg='white',
                 justify='left', wraplength=820).pack(anchor='w', padx=12, pady=(2, 8))


    def _show_maze_gen(self, r: dict):
        for w in list(self.tab1.winfo_children())[1:]:
            w.destroy()
        algo_names = {'dfs': 'DFS', 'bfs': 'BFS', 'prims': "Prim's"}
        headers = ['Algorithm', 'Dead Ends', 'Branch Factor', 'Longest Path', 'Time (ms)']
        rows = [
            [algo_names[a], r[a]['dead_ends'], r[a]['branching'],
             r[a]['longest'], r[a]['time_ms']]
            for a in ('dfs', 'bfs', 'prims')
        ]
        self._table(self.tab1, headers, rows,
                    best_cols={1: 'min', 2: 'max', 3: 'max'})
        self._mini_bar_chart(self.tab1, ['DFS', 'BFS', "Prim's"],
                             [r[a]['dead_ends'] for a in ('dfs', 'bfs', 'prims')],
                             "Dead Ends Comparison",
                             [(22, 163, 74), (37, 99, 235), (202, 138, 4)])
        self._text_block(self.tab1,
            "DFS produces the most dead ends (long winding paths — classic maze feel).\n"
            "BFS expands outward evenly — fewer dead ends, more open structure.\n"
            "Prim's gives balanced branching — RECOMMENDED for gameplay. Good mix of "
            "corridors and open areas, consistent path lengths.")

    def _show_minimax(self, r: dict):
        for w in list(self.tab2.winfo_children())[1:]:
            w.destroy()
        headers = ['Depth', 'Minimax Nodes', 'Alpha-Beta Nodes',
                   'Pruned', 'Pruning %']
        rows = [
            [d, r[d]['mm_nodes'], r[d]['ab_nodes'],
             r[d]['ab_pruned'], f"{r[d]['pruning_pct']}%"]
            for d in sorted(r)
        ]
        self._table(self.tab2, headers, rows, best_cols={2: 'min', 4: 'max'})
        self._mini_bar_chart(self.tab2,
                             [f"d={d}" for d in sorted(r)],
                             [r[d]['ab_nodes'] for d in sorted(r)],
                             "Alpha-Beta Nodes Evaluated by Depth",
                             [(37, 99, 235)] * 5)
        self._text_block(self.tab2,
            "Alpha-Beta pruning eliminates branches that cannot affect the final decision.\n"
            "With branching factor ~3, Alpha-Beta reduces nodes from O(b^d) to O(b^(d/2)).\n"
            "Depth 4 provides strong play with acceptable latency. Depth 5+ may cause UI lag.")

    def _show_astar(self, r: dict):
        for w in list(self.tab3.winfo_children())[1:]:
            w.destroy()
        sizes = sorted(r)
        headers = ['Maze Size', 'A* Nodes', 'UCS Nodes', 'Path Length', 'Same Optimal?']
        rows = [
            [f"{sz}×{sz}", r[sz]['astar_nodes'], r[sz]['ucs_nodes'],
             r[sz]['path_len'], '✓ Yes' if r[sz]['same_optimal'] else '✗ No']
            for sz in sizes
        ]
        self._table(self.tab3, headers, rows, best_cols={1: 'min', 2: 'min'})
        self._mini_bar_chart(self.tab3,
                             [f"{sz}×{sz}" for sz in sizes],
                             [r[sz]['ucs_nodes'] - r[sz]['astar_nodes'] for sz in sizes],
                             "Extra Nodes UCS Expands vs A* (lower is better for A*)",
                             [(220, 38, 38)] * 5)
        self._text_block(self.tab3,
            "A* uses the Manhattan distance heuristic to focus search toward the goal.\n"
            "UCS explores all directions uniformly — correct but slower in open spaces.\n"
            "Both always find the optimal path. A* is PREFERRED for the monster agent.")

    def _show_csp(self, r: dict):
        for w in list(self.tab4.winfo_children())[1:]:
            w.destroy()
        headers = ['Method', 'Min Dist', 'Violations', 'Avg Dist', 'Time (ms)']
        rows = [
            ['CSP', r['csp']['min_dist'], r['csp']['violations'],
             r['csp']['avg_dist'], r['csp']['time_ms']],
            ['Random', r['random']['min_dist'], r['random']['violations'],
             r['random']['avg_dist'], r['random']['time_ms']],
        ]
        self._table(self.tab4, headers, rows,
                    best_cols={1: 'max', 2: 'min', 3: 'max'})
        self._mini_bar_chart(self.tab4,
                             ['CSP', 'Random'],
                             [r['csp']['min_dist'], r['random']['min_dist']],
                             "Minimum Distance Between Coins (higher = better spread)",
                             [(22, 163, 74), (220, 38, 38)])
        self._text_block(self.tab4,
            "CSP with backtracking enforces a minimum distance constraint between coins.\n"
            "Random placement often clusters coins, reducing gameplay spread.\n"
            "CSP guarantees zero constraint violations; random placement averages several.\n"
            "Trade-off: CSP is slower but produces a far superior gameplay experience.")

    def _mini_bar_chart(self, parent, labels: list, values: list,
                        title: str, colors: list):
        from PIL import Image, ImageDraw, ImageFont, ImageTk

        W, H = 700, 160
        pad = {'l': 50, 'r': 20, 't': 30, 'b': 35}
        cw = W - pad['l'] - pad['r']
        ch = H - pad['t'] - pad['b']

        img = Image.new('RGB', (W, H), (255, 255, 255))
        draw = ImageDraw.Draw(img)

        max_v = max(values, default=1) * 1.2 or 1

        n = len(labels)
        bar_w = max(10, int(cw / (n * 1.6)))
        gap = cw // n - bar_w

        # Title
        draw.text((W // 2, 6), title, fill=(50, 47, 40), anchor='mt')

        # Grid lines
        for i in range(5):
            v = max_v * i / 4
            y = int(pad['t'] + ch - (v / max_v) * ch)
            draw.line([(pad['l'], y), (pad['l'] + cw, y)], fill=(220, 215, 205), width=1)
            draw.text((pad['l'] - 4, y), str(int(v)), fill=(110, 100, 85), anchor='rm')

        # Bars
        for i, (lbl, val, col) in enumerate(zip(labels, values, colors)):
            bh = int((val / max_v) * ch)
            bx = pad['l'] + i * (cw // n) + gap // 2
            by = pad['t'] + ch - bh
            draw.rounded_rectangle([bx, by, bx + bar_w, pad['t'] + ch],
                                   radius=3, fill=col)
            if bh > 14:
                draw.text((bx + bar_w // 2, by + bh // 2), str(int(val)),
                          fill=(255, 255, 255), anchor='mm')
            draw.text((bx + bar_w // 2, pad['t'] + ch + 5), lbl,
                      fill=(50, 47, 40), anchor='mt')

        photo = ImageTk.PhotoImage(img)
        canvas = tk.Canvas(parent, width=W, height=H, bg='white', highlightthickness=0)
        canvas.pack(padx=12, pady=4)
        canvas.create_image(0, 0, anchor='nw', image=photo)
        canvas._photo = photo  # prevent GC


def open_analysis_window(parent):
    win = AnalysisWindow(parent)
    win._run()
    return win

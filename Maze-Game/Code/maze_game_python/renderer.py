from __future__ import annotations
import tkinter as tk
from PIL import Image, ImageDraw, ImageTk
from typing import Callable, Optional

C = {
    'wall':        (45, 42, 36),
    'path':        (250, 249, 246),
    'path_alt':    (237, 233, 223),
    'human':       (37, 99, 235),
    'ai':          (22, 163, 74),
    'monster':     (220, 38, 38),
    'coin':        (202, 138, 4),
    'coin_shine':  (255, 255, 255),
    'exit_locked': (124, 58, 237),
    'exit_open':   (234, 88, 12),
    'bg':          (248, 247, 244),
    'panel_bg':    (255, 255, 255),
    'border':      (200, 195, 185),
    'text_dark':   (50, 47, 40),
    'text_muted':  (110, 100, 85),
    'human_tag':   '#2563eb',
    'ai_tag':      '#16a34a',
    'monster_tag': '#dc2626',
    'system_tag':  '#6b7280',
}

CELL = 18
MIN_CELL = 8
MAX_CANVAS = 540


class GameRenderer:
    def __init__(self, root: tk.Tk, on_key: Callable,
                 on_new_game: Callable, on_algo_change: Callable):
        self.root = root
        self.on_key = on_key
        self.on_new_game = on_new_game
        self.on_algo_change = on_algo_change
        self.cell = CELL
        self._photo: Optional[ImageTk.PhotoImage] = None

        root.title("Intelligent Multi-Agent Maze Game")
        root.configure(bg=self._hex(C['bg']))
        root.resizable(False, False)
        self._build_ui()
        root.bind('<KeyPress>', self._key_handler)
        root.focus_set()

    def _hex(self, rgb: tuple) -> str:
        return '#%02x%02x%02x' % rgb

    def _build_ui(self):
        main = tk.Frame(self.root, bg=self._hex(C['bg']))
        main.pack(fill='both', expand=True, padx=12, pady=12)
        left = tk.Frame(main, bg=self._hex(C['panel_bg']), relief='solid', bd=1)
        left.pack(side='left', fill='y', padx=(0, 10))
        self._build_left_panel(left)
        center = tk.Frame(main, bg=self._hex(C['bg']))
        center.pack(side='left', fill='both', expand=True)
        self._build_canvas(center)
        right = tk.Frame(main, bg=self._hex(C['panel_bg']), relief='solid', bd=1)
        right.pack(side='left', fill='y', padx=(10, 0))
        self._build_log_panel(right)

    def _label(self, parent, text, bold=False, size=10, color=None, **kwargs):
        font = ('Segoe UI', size, 'bold' if bold else 'normal')
        fg = self._hex(color or C['text_dark'])
        return tk.Label(parent, text=text, font=font, fg=fg,
                        bg=self._hex(C['panel_bg']), **kwargs)

    def _build_left_panel(self, parent):
        pad = {'padx': 10, 'pady': 3}
        self._label(parent, "⚙  Settings", bold=True, size=11).pack(anchor='w', **pad)
        tk.Frame(parent, height=1, bg=self._hex(C['border'])).pack(fill='x', padx=8)

        self._label(parent, "Maze Algorithm").pack(anchor='w', **pad)
        self.algo_var = tk.StringVar(value='prims')
        for val, lbl in [('prims', "Prim's (Recommended)"), ('dfs', 'DFS'), ('bfs', 'BFS')]:
            tk.Radiobutton(
                parent, text=lbl, variable=self.algo_var, value=val, command=lambda: None,
                bg=self._hex(C['panel_bg']), font=('Segoe UI', 9),
                fg=self._hex(C['text_dark']), activebackground=self._hex(C['panel_bg']),
            ).pack(anchor='w', padx=14)

        self._label(parent, "Maze Size").pack(anchor='w', **pad)
        self.size_var = tk.IntVar(value=21)
        self.size_slider = tk.Scale(
            parent, from_=11, to=35, orient='horizontal', variable=self.size_var, length=160,
            bg=self._hex(C['panel_bg']), troughcolor=self._hex(C['border']),
            highlightthickness=0, font=('Segoe UI', 8),
        )
        self.size_slider.pack(padx=10)

        self._label(parent, "AI Search Depth").pack(anchor='w', **pad)
        self.depth_var = tk.IntVar(value=4)
        tk.Scale(
            parent, from_=2, to=6, orient='horizontal', variable=self.depth_var, length=160,
            bg=self._hex(C['panel_bg']), troughcolor=self._hex(C['border']),
            highlightthickness=0, font=('Segoe UI', 8),
        ).pack(padx=10)

        self._label(parent, "Monster Speed (every N turns)").pack(anchor='w', **pad)
        self.speed_var = tk.IntVar(value=1)
        tk.Scale(
            parent, from_=1, to=4, orient='horizontal', variable=self.speed_var, length=160,
            bg=self._hex(C['panel_bg']), troughcolor=self._hex(C['border']),
            highlightthickness=0, font=('Segoe UI', 8),
        ).pack(padx=10)

        self._label(parent, "Monster Algorithm").pack(anchor='w', **pad)
        self.use_astar_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            parent, text="Use A* (uncheck for UCS)", variable=self.use_astar_var,
            bg=self._hex(C['panel_bg']), font=('Segoe UI', 9),
            fg=self._hex(C['text_dark']), activebackground=self._hex(C['panel_bg']),
        ).pack(anchor='w', padx=14)

        tk.Frame(parent, height=1, bg=self._hex(C['border'])).pack(fill='x', padx=8, pady=6)
        self.new_btn = tk.Button(
            parent, text="▶  New Game", command=self.on_new_game,
            bg='#16a34a', fg='white', font=('Segoe UI', 11, 'bold'),
            relief='flat', padx=16, pady=6, cursor='hand2',
        )
        self.new_btn.pack(padx=10, pady=8, fill='x')
        tk.Frame(parent, height=1, bg=self._hex(C['border'])).pack(fill='x', padx=8)

        self._label(parent, "📊  Stats", bold=True, size=11).pack(anchor='w', padx=10, pady=(8, 2))

        def stat_row(label, var_name, color=None):
            f = tk.Frame(parent, bg=self._hex(C['panel_bg']))
            f.pack(fill='x', padx=10, pady=1)
            tk.Label(f, text=label, font=('Segoe UI', 9), fg=self._hex(color or C['text_muted']),
                     bg=self._hex(C['panel_bg']), width=14, anchor='w').pack(side='left')
            lbl = tk.Label(f, text='—', font=('Segoe UI', 9, 'bold'),
                           fg=self._hex(C['text_dark']), bg=self._hex(C['panel_bg']))
            lbl.pack(side='left')
            setattr(self, var_name, lbl)

        stat_row("Your Coins:", 'lbl_human_score', C['human'])
        stat_row("AI Coins:", 'lbl_ai_score', C['ai'])
        stat_row("Turn:", 'lbl_turn')
        stat_row("Coins Left:", 'lbl_coins')
        stat_row("Exit Status:", 'lbl_exit')

        tk.Frame(parent, height=1, bg=self._hex(C['border'])).pack(fill='x', padx=8, pady=4)
        self._label(parent, "🤖  AI Debug", bold=True, size=11).pack(anchor='w', padx=10, pady=(4, 2))
        stat_row("MM Nodes:", 'lbl_mm_nodes')
        stat_row("MM Pruned:", 'lbl_mm_pruned')
        stat_row("MM Score:", 'lbl_mm_score')
        stat_row("Monster Target:", 'lbl_mon_target')
        stat_row("Monster Path:", 'lbl_mon_path')
        stat_row("Monster Algo:", 'lbl_mon_algo')

        tk.Frame(parent, height=1, bg=self._hex(C['border'])).pack(fill='x', padx=8, pady=6)
        self._label(parent, "🗺  Legend", bold=True, size=11).pack(anchor='w', padx=10)
        for color, text in [
            (C['human'], "H  — You (Human)"), (C['ai'], "A  — AI Player"),
            (C['monster'], "M  — Monster"), (C['coin'], "●  — Coin"),
            (C['exit_locked'], "⬛ — Exit (locked)"), (C['exit_open'], "⬛ — Exit (open)"),
        ]:
            f = tk.Frame(parent, bg=self._hex(C['panel_bg']))
            f.pack(anchor='w', padx=14, pady=1)
            tk.Label(f, width=2, bg=self._hex(color)).pack(side='left', padx=(0, 6))
            tk.Label(f, text=text, font=('Segoe UI', 8), fg=self._hex(C['text_muted']),
                     bg=self._hex(C['panel_bg'])).pack(side='left')

        self._label(parent, "Controls: WASD / Arrow Keys",
                    size=8, color=C['text_muted']).pack(pady=(8, 4))

    def _build_canvas(self, parent):
        self._label_widget = tk.Label(
            parent, text="Press ▶ New Game to start",
            font=('Segoe UI', 13, 'bold'),
            fg=self._hex(C['text_dark']), bg=self._hex(C['bg']),
        )
        self._label_widget.pack(pady=(0, 6))
        self.canvas = tk.Canvas(
            parent, width=MAX_CANVAS, height=MAX_CANVAS,
            bg=self._hex(C['wall']), highlightthickness=0,
        )
        self.canvas.pack()

    def _build_log_panel(self, parent):
        self._label(parent, "📜  Game Log", bold=True, size=11).pack(anchor='w', padx=10, pady=(8, 4))
        tk.Frame(parent, height=1, bg=self._hex(C['border'])).pack(fill='x', padx=8)
        log_frame = tk.Frame(parent, bg=self._hex(C['panel_bg']))
        log_frame.pack(fill='both', expand=True, padx=4, pady=4)
        scrollbar = tk.Scrollbar(log_frame)
        scrollbar.pack(side='right', fill='y')
        self.log_text = tk.Text(
            log_frame, width=30, height=32, font=('Consolas', 8), wrap='word',
            bg=self._hex(C['panel_bg']), fg=self._hex(C['text_dark']),
            relief='flat', yscrollcommand=scrollbar.set, state='disabled',
        )
        self.log_text.pack(side='left', fill='both', expand=True)
        scrollbar.config(command=self.log_text.yview)
        self.log_text.tag_config('human', foreground=C['human_tag'])
        self.log_text.tag_config('ai', foreground=C['ai_tag'])
        self.log_text.tag_config('monster', foreground=C['monster_tag'])
        self.log_text.tag_config('system', foreground=C['system_tag'])

    def _key_handler(self, event):
        mapping = {
            'Up': (-1, 0), 'w': (-1, 0), 'W': (-1, 0),
            'Down': (1, 0), 's': (1, 0), 'S': (1, 0),
            'Left': (0, -1), 'a': (0, -1), 'A': (0, -1),
            'Right': (0, 1), 'd': (0, 1), 'D': (0, 1),
        }
        if event.keysym in mapping:
            self.on_key(*mapping[event.keysym])

    def compute_cell_size(self, maze_size: int) -> int:
        return max(min(MAX_CANVAS // maze_size, CELL), MIN_CELL)

    def render(self, state):
        maze = state.maze
        rows, cols = len(maze), len(maze[0])
        self.cell = self.compute_cell_size(rows)
        cell = self.cell
        w, h = cols * cell, rows * cell
        img = Image.new('RGB', (w, h), C['wall'])
        draw = ImageDraw.Draw(img)

        for r in range(rows):
            for c in range(cols):
                if maze[r][c] == 0:
                    color = C['path'] if (r + c) % 2 == 0 else C['path_alt']
                    draw.rectangle([c*cell, r*cell, c*cell+cell-1, r*cell+cell-1], fill=color)

        er, ec = state.exit_pos
        exit_color = C['exit_open'] if state.exit_unlocked else C['exit_locked']
        draw.rounded_rectangle([ec*cell+1, er*cell+1, ec*cell+cell-2, er*cell+cell-2],
                               radius=3, fill=exit_color)

        for cr, cc in state.coins:
            cx = cc*cell + cell//2
            cy = cr*cell + cell//2
            r_coin = max(2, cell//4)
            draw.ellipse([cx-r_coin, cy-r_coin, cx+r_coin, cy+r_coin], fill=C['coin'])
            if cell >= 12:
                shine_r = max(1, r_coin//3)
                sx, sy = cx - r_coin//3, cy - r_coin//3
                draw.ellipse([sx-shine_r, sy-shine_r, sx+shine_r, sy+shine_r],
                             fill=C['coin_shine'])

        self._draw_agent(draw, state.human_pos, C['human'], cell)
        self._draw_agent(draw, state.ai_pos, C['ai'], cell)
        self._draw_agent(draw, state.monster_pos, C['monster'], cell)

        self.canvas.config(width=w, height=h)
        self._photo = ImageTk.PhotoImage(img)
        self.canvas.delete('all')
        self.canvas.create_image(0, 0, anchor='nw', image=self._photo)
        self._update_stats(state)
        self._update_log(state.log)

    def _draw_agent(self, draw: ImageDraw.Draw, pos: list, color: tuple, cell: int):
        r, c = pos
        cx, cy = c*cell + cell//2, r*cell + cell//2
        radius = max(3, int(cell * 0.36))
        draw.ellipse([cx-radius-2, cy-radius-2, cx+radius+2, cy+radius+2], fill=color[:3])
        draw.ellipse([cx-radius, cy-radius, cx+radius, cy+radius], fill=color)
        if cell >= 12:
            hl_r = max(1, radius//3)
            hx, hy = cx - radius//3, cy - radius//3
            draw.ellipse([hx-hl_r, hy-hl_r, hx+hl_r, hy+hl_r], fill=(255, 255, 255))

    def _update_stats(self, state):
        self.lbl_human_score.config(text=str(state.human_coins))
        self.lbl_ai_score.config(text=str(state.ai_coins))
        self.lbl_turn.config(text=str(state.turn))
        self.lbl_coins.config(text=str(len(state.coins)))
        self.lbl_exit.config(
            text="OPEN" if state.exit_unlocked else f"T-{max(0, 15 - state.turn)}",
            fg='#ea580c' if state.exit_unlocked else '#7c3aed',
        )
        ai = state.last_ai_info
        if ai:
            self.lbl_mm_nodes.config(text=str(ai.get('nodes_evaluated', '—')))
            self.lbl_mm_pruned.config(text=str(ai.get('nodes_pruned', '—')))
            self.lbl_mm_score.config(text=f"{ai.get('score', 0):.1f}")
        mon = state.last_monster_info
        if mon:
            self.lbl_mon_target.config(text=mon.get('target', '—'))
            self.lbl_mon_path.config(text=str(mon.get('path_length', '—')))
            self.lbl_mon_algo.config(text=mon.get('algorithm', '—'))

    def _update_log(self, log_lines: list):
        self.log_text.config(state='normal')
        self.log_text.delete('1.0', 'end')
        for line in log_lines[-35:]:
            tag = 'system'
            if 'You' in line or 'Human' in line or 'human' in line:
                tag = 'human'
            elif 'AI' in line or 'ai' in line:
                tag = 'ai'
            elif 'Monster' in line or 'monster' in line:
                tag = 'monster'
            self.log_text.insert('end', line + '\n', tag)
        self.log_text.see('end')
        self.log_text.config(state='disabled')

    def show_game_over(self, winner: str, human_coins: int, ai_coins: int):
        if winner == 'human':
            title, sub = "You Win! 🏆", f"You escaped with {human_coins} coins. AI had {ai_coins}."
        else:
            title, sub = "AI Wins! 🤖", f"AI escaped with {ai_coins} coins. You had {human_coins}."
        cw = self.canvas.winfo_width() or MAX_CANVAS
        ch = self.canvas.winfo_height() or MAX_CANVAS
        self.canvas.create_rectangle(0, 0, cw, ch, fill='', stipple='gray25')
        self.canvas.create_rectangle(cw//4, ch//3, 3*cw//4, 2*ch//3,
                                     fill='#1a1a2e', outline='#6366f1', width=2)
        self.canvas.create_text(cw//2, ch//3 + 40, text=title,
                                font=('Segoe UI', 18, 'bold'), fill='white')
        self.canvas.create_text(cw//2, ch//3 + 80, text=sub,
                                font=('Segoe UI', 10), fill='#d1d5db')
        self.canvas.create_text(cw//2, ch//3 + 110, text="Press ▶ New Game to play again",
                                font=('Segoe UI', 9), fill='#9ca3af')

    def set_title_text(self, text: str):
        self._label_widget.config(text=text)

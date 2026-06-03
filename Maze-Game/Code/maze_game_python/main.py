import tkinter as tk
import threading

from maze_generator import MazeGenerator
from game_state import GameState, UNLOCK_TURN
from ai_player import MinimaxAI
from monster_agent import MonsterAgent
from csp_module import CSPModule
from renderer import GameRenderer
from analysis import open_analysis_window

AI_DELAY_MS = 200
MON_DELAY_MS = 320


class MazeGame:
    def __init__(self):
        self.root = tk.Tk()
        self.state: GameState | None = None
        self._ai_pending = False

        self.renderer = GameRenderer(
            root=self.root,
            on_key=self._on_human_key,
            on_new_game=self._new_game,
            on_algo_change=lambda: None,
        )

        menu_bar = tk.Menu(self.root)
        view_menu = tk.Menu(menu_bar, tearoff=0)
        view_menu.add_command(label="Algorithm Analysis (Part 7)",
                              command=lambda: open_analysis_window(self.root))
        menu_bar.add_cascade(label="View", menu=view_menu)
        self.root.config(menu=menu_bar)

    def _new_game(self):
        algo = self.renderer.algo_var.get()
        size = self.renderer.size_var.get()
        if size % 2 == 0:
            size += 1
        depth = self.renderer.depth_var.get()
        move_every = self.renderer.speed_var.get()
        use_astar = self.renderer.use_astar_var.get()

        gen = MazeGenerator(size, size)
        maze = gen.generate(algo)['maze']

        human_pos = [1, 1]
        ai_pos = [size - 2, size - 2]
        exit_pos = self._find_exit(maze, size)
        monster_pos = self._find_monster_start(maze, size)

        csp = CSPModule(min_distance=3, num_coins=max(6, size * size // 40))
        occupied = [human_pos, ai_pos, monster_pos, exit_pos]
        coin_res = csp.place_coins(maze, occupied)
        coins = coin_res['coins']

        self.state = GameState(
            maze=maze, size=size,
            human_pos=human_pos, ai_pos=ai_pos,
            monster_pos=monster_pos, exit_pos=exit_pos,
            coins=coins, total_coins=len(coins),
            human_coins=0, ai_coins=0, turn=0, phase='human',
        )
        self.state.add_log(f"New game! {algo.upper()} maze {size}×{size}")
        self.state.add_log(f"{len(coins)} coins placed by CSP.")
        self.state.add_log(f"Exit unlocks at turn {UNLOCK_TURN}.")

        self._minimax_depth = depth
        self._monster = MonsterAgent(use_astar=use_astar, move_every=move_every)
        self._ai_pending = False
        self.renderer.set_title_text(f"{algo.upper()} {size}×{size} | Use WASD / Arrow keys")
        self.renderer.render(self.state)

    def _find_exit(self, maze: list, size: int) -> list:
        er = size - 2
        for ec in range(1, size - 1):
            if maze[er][ec] == 0:
                return [er, ec]
        return [1, size - 2]

    def _find_monster_start(self, maze: list, size: int) -> list:
        mid = size // 2
        for r in range(mid, size - 1):
            for c in range(mid, size - 1):
                if maze[r][c] == 0:
                    return [r, c]
        return [mid, mid]

    def _on_human_key(self, dr: int, dc: int):
        if not self.state or self.state.game_over or self._ai_pending:
            return
        if self.state.phase != 'human':
            return
        moved = self.state.apply_human_move(dr, dc)
        if not moved:
            return
        self.renderer.render(self.state)
        if self.state.game_over:
            self.renderer.show_game_over(
                self.state.winner, self.state.human_coins, self.state.ai_coins)
            return
        self._ai_pending = True
        self.root.after(AI_DELAY_MS, self._do_ai_turn)

    def _do_ai_turn(self):
        if not self.state or self.state.game_over:
            self._ai_pending = False
            return

        def run_minimax():
            ai = MinimaxAI(depth=self._minimax_depth)
            info = ai.get_best_move(self.state.as_minimax_state())
            self.root.after(0, lambda: self._apply_ai_result(info))

        threading.Thread(target=run_minimax, daemon=True).start()

    def _apply_ai_result(self, info: dict):
        if not self.state or self.state.game_over:
            self._ai_pending = False
            return
        self.state.apply_ai_move(info.get('move'), info)
        self.renderer.render(self.state)
        if self.state.game_over:
            self._ai_pending = False
            self.renderer.show_game_over(
                self.state.winner, self.state.human_coins, self.state.ai_coins)
            return
        self.root.after(MON_DELAY_MS, self._do_monster_turn)

    def _do_monster_turn(self):
        if not self.state or self.state.game_over:
            self._ai_pending = False
            return
        if self.state.turn % self._monster.move_every == 0:
            info = self._monster.get_next_move(
                maze=self.state.maze,
                monster_pos=self.state.monster_pos,
                human_pos=self.state.human_pos,
                ai_pos=self.state.ai_pos,
                human_score=self.state.human_coins,
                ai_score=self.state.ai_coins,
            )
            self.state.apply_monster_move(info['next_pos'], info)
        else:
            # monster skips this turn but turn counter still advances
            self.state.turn += 1
            if not self.state.exit_unlocked and self.state.turn >= UNLOCK_TURN:
                self.state.exit_unlocked = True
                self.state.add_log("EXIT UNLOCKED! Reach it to win!")
            self.state.phase = 'human'

        if len(self.state.coins) == 0 and not self.state.game_over:
            csp = CSPModule(min_distance=3, num_coins=self.state.total_coins)
            occupied = [self.state.human_pos, self.state.ai_pos,
                        self.state.monster_pos, self.state.exit_pos]
            res = csp.place_coins(self.state.maze, occupied)
            self.state.refill_coins(res['coins'])

        self.renderer.render(self.state)
        self._ai_pending = False

    def run(self):
        self.root.mainloop()


if __name__ == '__main__':
    game = MazeGame()
    game.run()

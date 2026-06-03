from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional

UNLOCK_TURN = 15


@dataclass
class GameState:
    maze: list[list[int]]
    size: int
    human_pos: list[int]
    ai_pos: list[int]
    monster_pos: list[int]
    exit_pos: list[int]
    coins: list[list[int]] = field(default_factory=list)
    total_coins: int = 0
    human_coins: int = 0
    ai_coins: int = 0
    turn: int = 0
    phase: str = 'human'           # 'human' | 'ai' | 'monster'
    exit_unlocked: bool = False
    game_over: bool = False
    winner: Optional[str] = None   # 'human' | 'ai'
    last_ai_info: dict = field(default_factory=dict)
    last_monster_info: dict = field(default_factory=dict)
    log: list[str] = field(default_factory=list)

    def add_log(self, msg: str):
        self.log.append(f"[T{self.turn}] {msg}")
        if len(self.log) > 60:
            self.log.pop(0)

    @staticmethod
    def manhattan(a: list, b: list) -> int:
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def coin_at(self, r: int, c: int) -> int:
        for i, (cr, cc) in enumerate(self.coins):
            if cr == r and cc == c:
                return i
        return -1

    def collect_coin(self, r: int, c: int, who: str) -> bool:
        idx = self.coin_at(r, c)
        if idx != -1:
            self.coins.pop(idx)
            if who == 'human':
                self.human_coins += 1
                self.add_log("You collected a coin! +1")
            else:
                self.ai_coins += 1
                self.add_log("AI collected a coin! +1")
            return True
        return False

    def check_capture(self, pos: list, who: str):
        if self.monster_pos == pos:
            if who == 'human':
                self.human_coins = max(0, self.human_coins - 2)
                self.add_log("Monster caught you! −2 coins")
            else:
                self.ai_coins = max(0, self.ai_coins - 2)
                self.add_log("Monster caught AI! −2 coins")

    def is_walkable(self, r: int, c: int) -> bool:
        return 0 <= r < self.size and 0 <= c < self.size and self.maze[r][c] == 0

    def apply_human_move(self, dr: int, dc: int) -> bool:
        if self.phase != 'human' or self.game_over:
            return False
        nr, nc = self.human_pos[0] + dr, self.human_pos[1] + dc
        if not self.is_walkable(nr, nc):
            return False
        self.human_pos = [nr, nc]
        self.collect_coin(nr, nc, 'human')
        self.add_log(f"You → ({nr},{nc})")
        if self.exit_unlocked and [nr, nc] == self.exit_pos:
            self.end_game('human')
            return True
        self.check_capture(self.human_pos, 'human')
        self.phase = 'ai'
        return True

    def apply_ai_move(self, new_pos: list, info: dict):
        if new_pos:
            self.ai_pos = new_pos
            self.collect_coin(new_pos[0], new_pos[1], 'ai')
            self.add_log(
                f"AI → ({new_pos[0]},{new_pos[1]}) "
                f"score:{info.get('score', 0):.1f} "
                f"nodes:{info.get('nodes_evaluated', 0)}"
            )
            if self.exit_unlocked and new_pos == self.exit_pos:
                self.end_game('ai')
                return
            self.check_capture(self.ai_pos, 'ai')
        self.last_ai_info = info
        self.phase = 'monster'

    def apply_monster_move(self, new_pos: list, info: dict):
        self.monster_pos = new_pos
        self.add_log(
            f"Monster → ({new_pos[0]},{new_pos[1]}) "
            f"chasing {info.get('target', '?')} "
            f"[{info.get('algorithm', 'A*')}]"
        )
        if self.monster_pos == self.human_pos:
            self.human_coins = max(0, self.human_coins - 2)
            self.add_log("Monster caught you! −2 coins")
        if self.monster_pos == self.ai_pos:
            self.ai_coins = max(0, self.ai_coins - 2)
            self.add_log("Monster caught AI! −2 coins")
        self.last_monster_info = info
        self.turn += 1
        if not self.exit_unlocked and self.turn >= UNLOCK_TURN:
            self.exit_unlocked = True
            self.add_log("EXIT UNLOCKED! Reach it to win!")
        self.phase = 'human'

    def refill_coins(self, new_coins: list):
        self.coins = [list(c) for c in new_coins]
        self.add_log(f"New coins placed by CSP! ({len(new_coins)} coins)")

    def end_game(self, winner: str):
        self.game_over = True
        self.winner = winner
        self.add_log(f"{'You' if winner == 'human' else 'AI'} escaped the maze!")

    def as_minimax_state(self) -> dict:
        return {
            'maze': self.maze,
            'ai_pos': self.ai_pos[:],
            'human_pos': self.human_pos[:],
            'monster_pos': self.monster_pos[:],
            'exit_pos': self.exit_pos[:],
            'coins': [c[:] for c in self.coins],
            'ai_coins': self.ai_coins,
            'human_coins': self.human_coins,
        }

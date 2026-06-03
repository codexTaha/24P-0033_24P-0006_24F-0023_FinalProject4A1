class GameNode:
    __slots__ = ('maze', 'ai_pos', 'human_pos', 'monster_pos', 'exit_pos',
                 'coins', 'ai_coins', 'human_coins')

    def __init__(self, maze, ai_pos, human_pos, monster_pos, exit_pos,
                 coins, ai_coins, human_coins):
        self.maze = maze
        self.ai_pos = ai_pos
        self.human_pos = human_pos
        self.monster_pos = monster_pos
        self.exit_pos = exit_pos
        self.coins = coins          # frozenset of (r,c)
        self.ai_coins = ai_coins
        self.human_coins = human_coins


class MinimaxAI:
    def __init__(self, depth: int = 4):
        self.depth = depth
        self.nodes_evaluated = 0
        self.nodes_pruned = 0

    def get_best_move(self, state: dict) -> dict:
        self.nodes_evaluated = 0
        self.nodes_pruned = 0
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
        moves = self._legal_moves(node.ai_pos, node.maze)
        if not moves:
            return {'move': None, 'score': 0, 'nodes_evaluated': 0, 'nodes_pruned': 0}
        best_score = float('-inf')
        best_move = moves[0]
        alpha = float('-inf')
        beta = float('inf')
        for move in moves:
            child = self._apply(node, move, 'ai')
            score = self._minimax(child, self.depth - 1, False, alpha, beta)
            if score > best_score:
                best_score = score
                best_move = move
            alpha = max(alpha, best_score)
        return {
            'move': list(best_move),
            'score': best_score,
            'nodes_evaluated': self.nodes_evaluated,
            'nodes_pruned': self.nodes_pruned,
        }

    def _minimax(self, node: GameNode, depth: int, is_max: bool,
                 alpha: float, beta: float) -> float:
        self.nodes_evaluated += 1
        if depth == 0 or self._is_terminal(node):
            return self._evaluate(node)
        pos = node.ai_pos if is_max else node.human_pos
        moves = self._legal_moves(pos, node.maze)
        if not moves:
            return self._evaluate(node)
        who = 'ai' if is_max else 'human'
        if is_max:
            value = float('-inf')
            for move in moves:
                child = self._apply(node, move, who)
                value = max(value, self._minimax(child, depth - 1, False, alpha, beta))
                alpha = max(alpha, value)
                if beta <= alpha:
                    self.nodes_pruned += 1
                    break
            return value
        else:
            value = float('inf')
            for move in moves:
                child = self._apply(node, move, who)
                value = min(value, self._minimax(child, depth - 1, True, alpha, beta))
                beta = min(beta, value)
                if beta <= alpha:
                    self.nodes_pruned += 1
                    break
            return value

    def _evaluate(self, node: GameNode) -> float:
        # score = coin advantage - exit distance - monster danger + nearby coin bonus
        coin_diff = node.ai_coins - node.human_coins
        dist_exit = self._manhattan(node.ai_pos, node.exit_pos)
        m_dist = self._manhattan(node.ai_pos, node.monster_pos)
        danger = max(0, (5 - m_dist) * 3) if m_dist < 5 else 0
        coin_proximity = sum(
            (5 - self._manhattan(node.ai_pos, c))
            for c in node.coins
            if self._manhattan(node.ai_pos, c) < 5
        )
        return coin_diff * 10 - dist_exit * 0.5 - danger + coin_proximity * 0.8

    @staticmethod
    def _legal_moves(pos: tuple, maze: list[list[int]]) -> list[tuple]:
        r, c = pos
        rows, cols = len(maze), len(maze[0])
        result = []
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and maze[nr][nc] == 0:
                result.append((nr, nc))
        return result

    @staticmethod
    def _apply(node: GameNode, new_pos: tuple, who: str) -> GameNode:
        coins = node.coins
        ai_coins = node.ai_coins
        human_coins = node.human_coins
        if who == 'ai':
            ai_pos = new_pos
            human_pos = node.human_pos
            if new_pos in coins:
                coins = coins - {new_pos}
                ai_coins += 1
        else:
            human_pos = new_pos
            ai_pos = node.ai_pos
            if new_pos in coins:
                coins = coins - {new_pos}
                human_coins += 1
        return GameNode(
            maze=node.maze, ai_pos=ai_pos, human_pos=human_pos,
            monster_pos=node.monster_pos, exit_pos=node.exit_pos,
            coins=coins, ai_coins=ai_coins, human_coins=human_coins,
        )

    @staticmethod
    def _is_terminal(node: GameNode) -> bool:
        return len(node.coins) == 0

    @staticmethod
    def _manhattan(a: tuple, b: tuple) -> int:
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

import random
import time


class CSPModule:
    def __init__(self, min_distance: int = 3, num_coins: int = 8):
        self.min_distance = min_distance
        self.num_coins = num_coins

    @staticmethod
    def _manhattan(a: tuple, b: tuple) -> int:
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def _consistent(self, cell: tuple, placed: list) -> bool:
        return all(self._manhattan(cell, p) >= self.min_distance for p in placed)

    def _backtrack(self, domain: list, placed: list, target: int) -> bool:
        if len(placed) == target:
            return True
        for cell in domain:
            if self._consistent(cell, placed):
                placed.append(cell)
                # prune domain: drop cells too close to the new placement
                reduced = [d for d in domain
                           if d != cell and self._manhattan(d, cell) >= self.min_distance]
                if self._backtrack(reduced, placed, target):
                    return True
                placed.pop()
        return False

    def place_coins(self, maze: list[list[int]], occupied: list = None) -> dict:
        if occupied is None:
            occupied = []
        occupied_set = set(map(tuple, occupied))
        rows, cols = len(maze), len(maze[0])
        domain = [
            (r, c)
            for r in range(1, rows - 1)
            for c in range(1, cols - 1)
            if maze[r][c] == 0 and (r, c) not in occupied_set
        ]
        random.shuffle(domain)
        placed = []
        t0 = time.perf_counter()
        success = self._backtrack(domain, placed, self.num_coins)
        elapsed = (time.perf_counter() - t0) * 1000
        return {
            'coins': [list(p) for p in placed],
            'success': success,
            'placed': len(placed),
            'time_ms': round(elapsed, 3),
        }

    @staticmethod
    def place_random(maze: list[list[int]], occupied: list = None, num_coins: int = 8) -> list:
        if occupied is None:
            occupied = []
        occupied_set = set(map(tuple, occupied))
        rows, cols = len(maze), len(maze[0])
        domain = [
            [r, c]
            for r in range(1, rows - 1)
            for c in range(1, cols - 1)
            if maze[r][c] == 0 and (r, c) not in occupied_set
        ]
        random.shuffle(domain)
        return domain[:num_coins]

    @staticmethod
    def analyze_coins(coins: list) -> dict:
        if len(coins) < 2:
            return {'min_dist': 0, 'avg_dist': 0.0, 'violations': 0}
        total, pairs, violations, min_d = 0, 0, 0, float('inf')
        for i in range(len(coins)):
            for j in range(i + 1, len(coins)):
                d = abs(coins[i][0] - coins[j][0]) + abs(coins[i][1] - coins[j][1])
                min_d = min(min_d, d)
                total += d
                pairs += 1
                if d < 3:
                    violations += 1
        return {
            'min_dist': min_d,
            'avg_dist': round(total / pairs, 2),
            'violations': violations,
        }

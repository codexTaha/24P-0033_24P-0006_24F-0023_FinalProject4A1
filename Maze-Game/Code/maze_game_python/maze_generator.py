import random
import time
from collections import deque

WALL = 1
PATH = 0


class MazeGenerator:
    def __init__(self, rows: int = 21, cols: int = 21):
        # odd dimensions keep wall/path cells aligned on a 2-step grid
        self.rows = rows if rows % 2 == 1 else rows + 1
        self.cols = cols if cols % 2 == 1 else cols + 1

    def _blank(self) -> list[list[int]]:
        return [[WALL] * self.cols for _ in range(self.rows)]

    def _cell_neighbors(self, r: int, c: int, step: int = 2) -> list[tuple[int, int]]:
        result = []
        for dr, dc in ((-step, 0), (step, 0), (0, -step), (0, step)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < self.rows and 0 <= nc < self.cols:
                result.append((nr, nc))
        return result

    def _carve(self, maze: list[list[int]], r1: int, c1: int, r2: int, c2: int):
        maze[(r1 + r2) // 2][(c1 + c2) // 2] = PATH
        maze[r2][c2] = PATH

    def generate_dfs(self) -> list[list[int]]:
        maze = self._blank()
        visited = [[False] * self.cols for _ in range(self.rows)]
        maze[1][1] = PATH
        visited[1][1] = True
        stack = [(1, 1)]
        while stack:
            r, c = stack[-1]
            neighbors = [(nr, nc) for nr, nc in self._cell_neighbors(r, c)
                         if not visited[nr][nc]]
            if neighbors:
                nr, nc = random.choice(neighbors)
                self._carve(maze, r, c, nr, nc)
                visited[nr][nc] = True
                stack.append((nr, nc))
            else:
                stack.pop()
        return maze

    def generate_bfs(self) -> list[list[int]]:
        maze = self._blank()
        visited = [[False] * self.cols for _ in range(self.rows)]
        maze[1][1] = PATH
        visited[1][1] = True
        queue = deque([(1, 1)])
        while queue:
            r, c = queue.popleft()
            neighbors = [(nr, nc) for nr, nc in self._cell_neighbors(r, c)
                         if not visited[nr][nc]]
            random.shuffle(neighbors)
            for nr, nc in neighbors:
                if not visited[nr][nc]:
                    self._carve(maze, r, c, nr, nc)
                    visited[nr][nc] = True
                    queue.append((nr, nc))
        return maze

    def generate_prims(self) -> list[list[int]]:
        maze = self._blank()
        in_maze = [[False] * self.cols for _ in range(self.rows)]
        maze[1][1] = PATH
        in_maze[1][1] = True
        frontier = list(self._cell_neighbors(1, 1))
        while frontier:
            idx = random.randrange(len(frontier))
            r, c = frontier.pop(idx)
            if in_maze[r][c]:
                continue
            nb_in = [(nr, nc) for nr, nc in self._cell_neighbors(r, c) if in_maze[nr][nc]]
            if nb_in:
                nr, nc = random.choice(nb_in)
                self._carve(maze, nr, nc, r, c)
                in_maze[r][c] = True
                for fn in self._cell_neighbors(r, c):
                    if not in_maze[fn[0]][fn[1]]:
                        frontier.append(fn)
        return maze

    def generate(self, algo: str = 'prims') -> dict:
        t0 = time.perf_counter()
        if algo == 'dfs':
            maze = self.generate_dfs()
        elif algo == 'bfs':
            maze = self.generate_bfs()
        else:
            maze = self.generate_prims()
        elapsed = (time.perf_counter() - t0) * 1000
        return {'maze': maze, 'time_ms': round(elapsed, 2), 'algo': algo}

    @staticmethod
    def analyze(maze: list[list[int]]) -> dict:
        rows, cols = len(maze), len(maze[0])
        dead_ends = 0
        branch_points = 0
        path_count = 0
        for r in range(1, rows - 1):
            for c in range(1, cols - 1):
                if maze[r][c] == PATH:
                    path_count += 1
                    open_n = sum(
                        1 for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
                        if 0 <= r + dr < rows and 0 <= c + dc < cols
                        and maze[r + dr][c + dc] == PATH
                    )
                    if open_n == 1:
                        dead_ends += 1
                    if open_n >= 3:
                        branch_points += 1
        # BFS longest shortest path from (1,1)
        dist = {(1, 1): 0}
        q = deque([(1, 1)])
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if (nr, nc) not in dist and 0 <= nr < rows and 0 <= nc < cols \
                        and maze[nr][nc] == PATH:
                    dist[(nr, nc)] = dist[(r, c)] + 1
                    q.append((nr, nc))
        longest = max(dist.values()) if dist else 0
        branching = branch_points / max(path_count, 1)
        return {
            'dead_ends': dead_ends,
            'branch_points': branch_points,
            'branching_factor': round(branching, 4),
            'longest_path': longest,
            'path_cells': path_count,
        }

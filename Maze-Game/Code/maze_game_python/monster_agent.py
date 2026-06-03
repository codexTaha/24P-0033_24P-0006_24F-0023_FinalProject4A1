import heapq


class AStarSearch:
    @staticmethod
    def find_path(maze: list[list[int]], start: tuple, goal: tuple) -> dict:
        rows, cols = len(maze), len(maze[0])

        def h(r: int, c: int) -> int:
            return abs(r - goal[0]) + abs(c - goal[1])

        open_heap = [(h(*start), 0, start[0], start[1])]
        g_score = {start: 0}
        parent = {start: None}
        nodes_expanded = 0

        while open_heap:
            f, g, r, c = heapq.heappop(open_heap)
            nodes_expanded += 1
            if (r, c) == goal:
                path = []
                cur = (r, c)
                while cur is not None:
                    path.append(cur)
                    cur = parent[cur]
                path.reverse()
                return {'path': path, 'nodes_expanded': nodes_expanded}
            if g > g_score.get((r, c), float('inf')):
                continue  # stale heap entry
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and maze[nr][nc] == 0:
                    ng = g + 1
                    if ng < g_score.get((nr, nc), float('inf')):
                        g_score[(nr, nc)] = ng
                        parent[(nr, nc)] = (r, c)
                        heapq.heappush(open_heap, (ng + h(nr, nc), ng, nr, nc))

        return {'path': [], 'nodes_expanded': nodes_expanded}


class UCSSearch:
    @staticmethod
    def find_path(maze: list[list[int]], start: tuple, goal: tuple) -> dict:
        rows, cols = len(maze), len(maze[0])
        open_heap = [(0, start[0], start[1])]
        cost = {start: 0}
        parent = {start: None}
        nodes_expanded = 0

        while open_heap:
            g, r, c = heapq.heappop(open_heap)
            nodes_expanded += 1
            if (r, c) == goal:
                path = []
                cur = (r, c)
                while cur is not None:
                    path.append(cur)
                    cur = parent[cur]
                path.reverse()
                return {'path': path, 'nodes_expanded': nodes_expanded}
            if g > cost.get((r, c), float('inf')):
                continue
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and maze[nr][nc] == 0:
                    ng = g + 1
                    if ng < cost.get((nr, nc), float('inf')):
                        cost[(nr, nc)] = ng
                        parent[(nr, nc)] = (r, c)
                        heapq.heappush(open_heap, (ng, nr, nc))

        return {'path': [], 'nodes_expanded': nodes_expanded}


class MonsterAgent:
    def __init__(self, use_astar: bool = True, move_every: int = 1):
        self.use_astar = use_astar
        self.move_every = move_every

    def get_next_move(
        self,
        maze: list[list[int]],
        monster_pos: tuple,
        human_pos: tuple,
        ai_pos: tuple,
        human_score: int,
        ai_score: int,
    ) -> dict:
        target = human_pos if human_score >= ai_score else ai_pos
        target_label = 'Human' if human_score >= ai_score else 'AI'
        searcher = AStarSearch if self.use_astar else UCSSearch
        result = searcher.find_path(maze, tuple(monster_pos), tuple(target))
        next_pos = result['path'][1] if len(result['path']) > 1 else tuple(monster_pos)
        manhattan = abs(monster_pos[0] - target[0]) + abs(monster_pos[1] - target[1])
        return {
            'next_pos': list(next_pos),
            'path_length': len(result['path']) - 1,
            'nodes_expanded': result['nodes_expanded'],
            'target': target_label,
            'distance': manhattan,
            'algorithm': 'A*' if self.use_astar else 'UCS',
        }

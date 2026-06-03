from analysis import (
    exp1_maze_gen, exp2_minimax_vs_alphabeta,
    exp3_astar_vs_ucs, exp4_csp_vs_random
)


def table(title: str, headers: list, rows: list):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print('='*60)
    col_w = [max(len(str(h)), max(len(str(r[i])) for r in rows)) + 2
             for i, h in enumerate(headers)]
    fmt = '  '.join(f"{{:<{w}}}" for w in col_w)
    print(fmt.format(*headers))
    print('  '.join('-' * w for w in col_w))
    for row in rows:
        print(fmt.format(*[str(v) for v in row]))


def main():
    print("\n" + "=" * 60)
    print("  PART 7 — ALGORITHM ANALYSIS")
    print("=" * 60)

    print("\n>>> Running Experiment 1: Maze Generation...", flush=True)
    r1 = exp1_maze_gen()
    names = {'dfs': 'DFS', 'bfs': 'BFS', 'prims': "Prim's"}
    table("1. Maze Generation Comparison (21×21, 8 runs avg)",
          ['Algorithm', 'Dead Ends', 'Branch Factor', 'Longest Path', 'Time (ms)'],
          [[names[a], r1[a]['dead_ends'], r1[a]['branching'],
            r1[a]['longest'], r1[a]['time_ms']]
           for a in ('dfs', 'bfs', 'prims')])
    print("\n  Analysis:")
    print("  DFS produces the most dead ends (winding corridors, classic maze feel).")
    print("  BFS creates open, layered structures with fewer dead ends.")
    print("  Prim's achieves best balance — RECOMMENDED for gameplay.")

    print("\n>>> Running Experiment 2: Minimax vs Alpha-Beta...", flush=True)
    r2 = exp2_minimax_vs_alphabeta()
    table("2. Minimax vs Alpha-Beta Pruning",
          ['Depth', 'Minimax Nodes', 'Alpha-Beta Nodes', 'Pruned', 'Savings %'],
          [[d, r2[d]['mm_nodes'], r2[d]['ab_nodes'],
            r2[d]['ab_pruned'], f"{r2[d]['pruning_pct']}%"]
           for d in sorted(r2)])
    print("\n  Analysis:")
    print("  Alpha-Beta prunes branches that cannot affect the final decision.")
    print("  In practice it reduces explored nodes significantly at depth 4+.")
    print("  Both algorithms choose the same best move — AB is strictly faster.")

    print("\n>>> Running Experiment 3: A* vs UCS...", flush=True)
    r3 = exp3_astar_vs_ucs()
    sizes = sorted(r3)
    table("3. A* vs UCS Pathfinding",
          ['Maze Size', 'A* Nodes', 'UCS Nodes', 'Path Len', 'Same Optimal?'],
          [[f"{sz}×{sz}", r3[sz]['astar_nodes'], r3[sz]['ucs_nodes'],
            r3[sz]['path_len'], '✓' if r3[sz]['same_optimal'] else '✗']
           for sz in sizes])
    print("\n  Analysis:")
    print("  A* (Manhattan heuristic) consistently expands fewer nodes than UCS.")
    print("  Both always find an optimal path — A* just gets there faster.")
    print("  A* is PREFERRED for the monster agent in all maze sizes.")

    print("\n>>> Running Experiment 4: CSP vs Random Coin Placement...", flush=True)
    r4 = exp4_csp_vs_random()
    table("4. CSP vs Random Coin Placement",
          ['Method', 'Min Dist', 'Violations', 'Avg Dist', 'Time (ms)'],
          [['CSP', r4['csp']['min_dist'], r4['csp']['violations'],
            r4['csp']['avg_dist'], r4['csp']['time_ms']],
           ['Random', r4['random']['min_dist'], r4['random']['violations'],
            r4['random']['avg_dist'], r4['random']['time_ms']]])
    print("\n  Analysis:")
    print("  CSP guarantees 0 constraint violations (min distance between coins).")
    print("  Random placement often clusters coins, reducing spread.")
    print("  CSP trades a small time cost for significantly better gameplay balance.")

    print("\n" + "=" * 60)
    print("  Analysis complete.")
    print("=" * 60 + "\n")


if __name__ == '__main__':
    main()

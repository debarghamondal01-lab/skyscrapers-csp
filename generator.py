# generator.py
# Instant, Strictly Unique Skyscrapers Puzzle Generator

import random
from csp_solver import SkyscrapersCSP


def _count_visible(line):
    count = 0
    max_seen = 0
    for h in line:
        if h > max_seen:
            count += 1
            max_seen = h
    return count


def _generate_latin_square(n):
    """Generate a uniformly randomized n x n Latin square via fast backtracking."""
    board = [[0] * n for _ in range(n)]
    row_used = [0] * n
    col_used = [0] * n
    total = n * n

    def fill(pos):
        if pos == total:
            return True
        r, c = divmod(pos, n)
        used = row_used[r] | col_used[c]
        vals = [v for v in range(1, n + 1) if not (used & (1 << (v - 1)))]
        random.shuffle(vals)
        for v in vals:
            bit = 1 << (v - 1)
            board[r][c] = v
            row_used[r] |= bit
            col_used[c] |= bit
            if fill(pos + 1):
                return True
            row_used[r] ^= bit
            col_used[c] ^= bit
            board[r][c] = 0
        return False

    fill(0)
    return board


def compute_clues(solution):
    n = len(solution)
    clues = {
        "top": [0] * n,
        "bottom": [0] * n,
        "left": [0] * n,
        "right": [0] * n,
    }
    for c in range(n):
        col = [solution[r][c] for r in range(n)]
        clues["top"][c] = _count_visible(col)
        clues["bottom"][c] = _count_visible(col[::-1])
    for r in range(n):
        row = solution[r]
        clues["left"][r] = _count_visible(row)
        clues["right"][r] = _count_visible(row[::-1])
    return clues


def has_unique_solution(n, clues, node_limit=200):
    """Returns True ONLY if exhaustively proven to have exactly 1 solution."""
    solver = SkyscrapersCSP(n, clues)
    count, hit_limit = solver.count_solutions(limit=2, node_limit=node_limit)
    return (count == 1) and (not hit_limit)


def generate_puzzle(n=4, difficulty="medium"):
    """
    Generate a valid Skyscrapers puzzle proven to have one and only one solution.
    """
    if n not in (4, 5, 6):
        raise ValueError("Grid size n must be 4, 5, or 6.")
    if difficulty not in ("easy", "medium", "hard"):
        raise ValueError("Difficulty must be easy, medium, or hard.")

    targets = {
        4: {"easy": 0, "medium": 6, "hard": 10},
        5: {"easy": 0, "medium": 6, "hard": 10},
        6: {"easy": 0, "medium": 5, "hard": 9},
    }
    target = targets[n][difficulty]
    node_limit = 150 if n <= 5 else 120

    while True:
        solution = _generate_latin_square(n)
        clues = compute_clues(solution)

        # Even easy (all clues) must be proven to have exactly 1 solution
        if not has_unique_solution(n, clues, node_limit=node_limit):
            continue

        if target == 0:
            return clues, solution

        positions = [(side, i) for side in ("top", "bottom", "left", "right") for i in range(n)]
        random.shuffle(positions)
        removed = 0

        for side, idx in positions:
            if removed >= target:
                break
            original = clues[side][idx]
            if original == 0:
                continue
            clues[side][idx] = 0
            if has_unique_solution(n, clues, node_limit=node_limit):
                removed += 1
            else:
                clues[side][idx] = original

        # Accept once we have a proven unique puzzle with meaningful clue removal
        min_removed = max(1, target - 3)
        if removed >= min_removed:
            return clues, solution

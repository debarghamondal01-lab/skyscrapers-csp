# csp_solver.py
# Skyscrapers CSP Solver
# Algorithms: Backtracking, Forward Checking, MRV, Degree Heuristic, LCV, AC-3 (with Line-GAC)

from collections import deque
from itertools import permutations

BIT_COUNT = [bin(i).count("1") for i in range(64)]
MASK_TO_VALS = [tuple(v for v in range(1, 7) if m & (1 << (v - 1))) for m in range(64)]
_PERMS_CACHE = {}


def _count_visible(line):
    count = 0
    max_seen = 0
    for h in line:
        if h > max_seen:
            count += 1
            max_seen = h
    return count


def _get_perms_table(n):
    """Precompute valid permutations of 1..n grouped by (start_clue, end_clue)."""
    if n in _PERMS_CACHE:
        return _PERMS_CACHE[n]

    table = {}
    for perm in permutations(range(1, n + 1)):
        l_vis = _count_visible(perm)
        r_vis = _count_visible(perm[::-1])
        bit_tuple = tuple(1 << (h - 1) for h in perm)
        for c1 in (0, l_vis):
            for c2 in (0, r_vis):
                key = (c1, c2)
                if key not in table:
                    table[key] = []
                table[key].append(bit_tuple)

    _PERMS_CACHE[n] = {k: tuple(v) for k, v in table.items()}
    return _PERMS_CACHE[n]


class SkyscrapersCSP:
    def __init__(self, n, clues, initial_board=None):
        self.n = n
        self.clues = {
            "top": list(clues.get("top", [0] * n)),
            "bottom": list(clues.get("bottom", [0] * n)),
            "left": list(clues.get("left", [0] * n)),
            "right": list(clues.get("right", [0] * n)),
        }
        self.board = [list(row) for row in initial_board] if initial_board else [[0] * n for _ in range(n)]
        self.variables = [(r, c) for r in range(n) for c in range(n)]
        self.neighbors = {}
        self.peers = [[] for _ in range(n * n)]
        self.row_indices = [tuple(r * n + c for c in range(n)) for r in range(n)]
        self.col_indices = [tuple(r * n + c for r in range(n)) for c in range(n)]

        table = _get_perms_table(n)
        self.row_cands = [table.get((self.clues["left"][r], self.clues["right"][r]), ()) for r in range(n)]
        self.col_cands = [table.get((self.clues["top"][c], self.clues["bottom"][c]), ()) for c in range(n)]

        self.nodes_explored = 0
        self.backtracks = 0

        self._initialize_neighbors()
        self.init_doms = self._initialize_domains()
        self._apply_clue_pruning(self.init_doms)
        self.domains = {
            (r, c): set(MASK_TO_VALS[self.init_doms[r * n + c]])
            for r in range(n)
            for c in range(n)
        }

    def _initialize_neighbors(self):
        n = self.n
        for r in range(n):
            for c in range(n):
                idx = r * n + c
                nb = set()
                p = []
                for i in range(n):
                    if i != c:
                        nb.add((r, i))
                        p.append(r * n + i)
                    if i != r:
                        nb.add((i, c))
                        p.append(i * n + c)
                self.neighbors[(r, c)] = nb
                self.peers[idx] = tuple(p)

    def _initialize_domains(self):
        n = self.n
        full_mask = (1 << n) - 1
        doms = [full_mask] * (n * n)
        for r in range(n):
            for c in range(n):
                val = self.board[r][c]
                if val != 0:
                    if 1 <= val <= n:
                        doms[r * n + c] = 1 << (val - 1)
                    else:
                        doms[r * n + c] = 0
        return doms

    def _apply_clue_pruning(self, doms):
        """Apply exact edge visibility distance bounds: h <= n - k + 1 + d."""
        n = self.n

        def prune_line(indices, clue):
            if not clue:
                return
            if clue == 1:
                doms[indices[0]] &= 1 << (n - 1)
                return
            if clue == n:
                for d, idx in enumerate(indices):
                    doms[idx] &= 1 << d
                return
            for d, idx in enumerate(indices):
                max_h = n - clue + 1 + d
                if max_h < n:
                    doms[idx] &= (1 << max_h) - 1

        for r in range(n):
            row = self.row_indices[r]
            prune_line(row, self.clues["left"][r])
            prune_line(row[::-1], self.clues["right"][r])

        for c in range(n):
            col = self.col_indices[c]
            prune_line(col, self.clues["top"][c])
            prune_line(col[::-1], self.clues["bottom"][c])

    def _revise_line(self, doms, indices, candidates):
        """Generalized Arc Consistency on one row or column using valid permutations."""
        n = self.n
        if n == 4:
            i0, i1, i2, i3 = indices
            d0, d1, d2, d3 = doms[i0], doms[i1], doms[i2], doms[i3]
            u0 = u1 = u2 = u3 = 0
            for b in candidates:
                if (d0 & b[0]) and (d1 & b[1]) and (d2 & b[2]) and (d3 & b[3]):
                    u0 |= b[0]
                    u1 |= b[1]
                    u2 |= b[2]
                    u3 |= b[3]
            if not u0:
                return None
            changed = []
            if u0 != d0:
                doms[i0] = u0
                changed.append(i0)
            if u1 != d1:
                doms[i1] = u1
                changed.append(i1)
            if u2 != d2:
                doms[i2] = u2
                changed.append(i2)
            if u3 != d3:
                doms[i3] = u3
                changed.append(i3)
            return changed

        if n == 5:
            i0, i1, i2, i3, i4 = indices
            d0, d1, d2, d3, d4 = doms[i0], doms[i1], doms[i2], doms[i3], doms[i4]
            u0 = u1 = u2 = u3 = u4 = 0
            for b in candidates:
                if (d0 & b[0]) and (d1 & b[1]) and (d2 & b[2]) and (d3 & b[3]) and (d4 & b[4]):
                    u0 |= b[0]
                    u1 |= b[1]
                    u2 |= b[2]
                    u3 |= b[3]
                    u4 |= b[4]
            if not u0:
                return None
            changed = []
            for idx, d, u in ((i0, d0, u0), (i1, d1, u1), (i2, d2, u2), (i3, d3, u3), (i4, d4, u4)):
                if u != d:
                    doms[idx] = u
                    changed.append(idx)
            return changed

        if n == 6:
            i0, i1, i2, i3, i4, i5 = indices
            d0, d1, d2, d3, d4, d5 = doms[i0], doms[i1], doms[i2], doms[i3], doms[i4], doms[i5]
            u0 = u1 = u2 = u3 = u4 = u5 = 0
            for b in candidates:
                if (
                    (d0 & b[0]) and (d1 & b[1]) and (d2 & b[2])
                    and (d3 & b[3]) and (d4 & b[4]) and (d5 & b[5])
                ):
                    u0 |= b[0]
                    u1 |= b[1]
                    u2 |= b[2]
                    u3 |= b[3]
                    u4 |= b[4]
                    u5 |= b[5]
            if not u0:
                return None
            changed = []
            for idx, d, u in (
                (i0, d0, u0), (i1, d1, u1), (i2, d2, u2),
                (i3, d3, u3), (i4, d4, u4), (i5, d5, u5),
            ):
                if u != d:
                    doms[idx] = u
                    changed.append(idx)
            return changed

        cur = [doms[i] for i in indices]
        union = [0] * n
        for b in candidates:
            ok = True
            for k in range(n):
                if not (cur[k] & b[k]):
                    ok = False
                    break
            if ok:
                for k in range(n):
                    union[k] |= b[k]
        if not union[0]:
            return None
        changed = []
        for k, idx in enumerate(indices):
            if union[k] != cur[k]:
                doms[idx] = union[k]
                changed.append(idx)
        return changed

    def _propagate_singletons(self, doms, queue_lines, in_queue, seed_cells=None):
        """Binary AC-3 inequality propagation for singleton domains."""
        n = self.n
        singletons = deque()
        if seed_cells is None:
            for idx, m in enumerate(doms):
                if m == 0:
                    return False
                if (m & (m - 1)) == 0:
                    singletons.append(idx)
        else:
            for idx in seed_cells:
                m = doms[idx]
                if m == 0:
                    return False
                if (m & (m - 1)) == 0:
                    singletons.append(idx)

        while singletons:
            idx = singletons.popleft()
            bit = doms[idx]
            if bit == 0 or (bit & (bit - 1)) != 0:
                return False
            for p in self.peers[idx]:
                pm = doms[p]
                if pm & bit:
                    new_pm = pm ^ bit
                    if new_pm == 0:
                        return False
                    doms[p] = new_pm
                    pr, pc = divmod(p, n)
                    for item in ((0, pr), (1, pc)):
                        if item not in in_queue:
                            in_queue.add(item)
                            queue_lines.append(item)
                    if (new_pm & (new_pm - 1)) == 0:
                        singletons.append(p)
        return True

    def ac3(self, doms, seed_cells=None):
        """AC-3 binary arc consistency + Line-GAC propagation to fixpoint."""
        n = self.n
        queue = deque()
        in_queue = set()

        if seed_cells is None:
            for r in range(n):
                queue.append((0, r))
                in_queue.add((0, r))
            for c in range(n):
                queue.append((1, c))
                in_queue.add((1, c))
        else:
            for idx in seed_cells:
                r, c = divmod(idx, n)
                for item in ((0, r), (1, c)):
                    if item not in in_queue:
                        in_queue.add(item)
                        queue.append(item)

        if not self._propagate_singletons(doms, queue, in_queue, seed_cells):
            return False

        while queue:
            kind, line_id = queue.popleft()
            in_queue.discard((kind, line_id))
            if kind == 0:
                changed = self._revise_line(doms, self.row_indices[line_id], self.row_cands[line_id])
            else:
                changed = self._revise_line(doms, self.col_indices[line_id], self.col_cands[line_id])

            if changed is None:
                return False
            if changed:
                for idx in changed:
                    r, c = divmod(idx, n)
                    other = (1, c) if kind == 0 else (0, r)
                    if other not in in_queue:
                        in_queue.add(other)
                        queue.append(other)
                if not self._propagate_singletons(doms, queue, in_queue, changed):
                    return False
        return True

    def _select_var_mrv_degree(self, doms, assigned_mask):
        """MRV (Minimum Remaining Values) + Degree Heuristic."""
        n = self.n
        best_idx = -1
        best_size = n + 1
        best_deg = -1

        for idx in range(n * n):
            if assigned_mask & (1 << idx):
                continue
            size = BIT_COUNT[doms[idx]]
            if size == 0:
                return -2
            if size < best_size:
                best_size = size
                best_idx = idx
                best_deg = -1
                if size == 1:
                    return idx
            elif size == best_size:
                if best_deg == -1:
                    best_deg = sum(1 for p in self.peers[best_idx] if not (assigned_mask & (1 << p)))
                deg = sum(1 for p in self.peers[idx] if not (assigned_mask & (1 << p)))
                if deg > best_deg:
                    best_deg = deg
                    best_idx = idx

        return best_idx

    def _order_values_lcv(self, idx, doms, assigned_mask):
        """LCV (Least Constraining Value) ordering."""
        vals = MASK_TO_VALS[doms[idx]]
        if len(vals) <= 1:
            return vals
        peers = self.peers[idx]
        return sorted(
            vals,
            key=lambda v: sum(
                1 for p in peers
                if not (assigned_mask & (1 << p)) and (doms[p] & (1 << (v - 1)))
            ),
        )

    def _forward_check_step(self, idx, val_bit, doms):
        """Forward Checking: prune peer domains and verify the affected row and column."""
        n = self.n
        new_doms = doms[:]
        new_doms[idx] = val_bit
        for p in self.peers[idx]:
            pm = new_doms[p]
            if pm & val_bit:
                pm ^= val_bit
                if pm == 0:
                    return None
                new_doms[p] = pm

        r, c = divmod(idx, n)
        if self._revise_line(new_doms, self.row_indices[r], self.row_cands[r]) is None:
            return None
        if self._revise_line(new_doms, self.col_indices[c], self.col_cands[c]) is None:
            return None
        return new_doms

    def _check_initial_board_consistent(self, doms):
        n = self.n
        for r in range(n):
            seen = 0
            for c in range(n):
                v = self.board[r][c]
                if v != 0:
                    bit = 1 << (v - 1)
                    if seen & bit:
                        return False
                    seen |= bit
        for c in range(n):
            seen = 0
            for r in range(n):
                v = self.board[r][c]
                if v != 0:
                    bit = 1 << (v - 1)
                    if seen & bit:
                        return False
                    seen |= bit
        for m in doms:
            if m == 0:
                return False
        return True

    def _validate_doms_complete(self, doms):
        n = self.n
        grid = [[MASK_TO_VALS[doms[r * n + c]][0] for c in range(n)] for r in range(n)]
        for r in range(n):
            row = grid[r]
            if len(set(row)) != n:
                return False
            if self.clues["left"][r] and _count_visible(row) != self.clues["left"][r]:
                return False
            if self.clues["right"][r] and _count_visible(row[::-1]) != self.clues["right"][r]:
                return False
        for c in range(n):
            col = [grid[r][c] for r in range(n)]
            if len(set(col)) != n:
                return False
            if self.clues["top"][c] and _count_visible(col) != self.clues["top"][c]:
                return False
            if self.clues["bottom"][c] and _count_visible(col[::-1]) != self.clues["bottom"][c]:
                return False
        return True

    def backtracking_search(self, use_forward_checking=True, use_ac3=False):
        self.nodes_explored = 0
        self.backtracks = 0
        doms = self.init_doms[:]
        if not self._check_initial_board_consistent(doms):
            return None

        n = self.n
        assigned_mask = 0
        for r in range(n):
            for c in range(n):
                if self.board[r][c] != 0:
                    idx = r * n + c
                    assigned_mask |= 1 << idx
                    if not use_ac3:
                        bit = doms[idx]
                        for p in self.peers[idx]:
                            if doms[p] & bit:
                                doms[p] ^= bit
                                if doms[p] == 0:
                                    return None

        if use_ac3:
            if not self.ac3(doms):
                return None

        full_assigned = (1 << (n * n)) - 1

        def backtrack(cur_doms, cur_assigned):
            self.nodes_explored += 1
            if cur_assigned == full_assigned:
                if self._validate_doms_complete(cur_doms):
                    return cur_doms
                return None

            idx = self._select_var_mrv_degree(cur_doms, cur_assigned)
            if idx < 0:
                return None

            next_assigned = cur_assigned | (1 << idx)
            for val in self._order_values_lcv(idx, cur_doms, cur_assigned):
                val_bit = 1 << (val - 1)
                if use_ac3:
                    next_doms = cur_doms[:]
                    next_doms[idx] = val_bit
                    if self.ac3(next_doms, seed_cells=(idx,)):
                        res = backtrack(next_doms, next_assigned)
                        if res is not None:
                            return res
                elif use_forward_checking:
                    next_doms = self._forward_check_step(idx, val_bit, cur_doms)
                    if next_doms is not None:
                        res = backtrack(next_doms, next_assigned)
                        if res is not None:
                            return res
                else:
                    next_doms = cur_doms[:]
                    next_doms[idx] = val_bit
                    res = backtrack(next_doms, next_assigned)
                    if res is not None:
                        return res
                self.backtracks += 1
            return None

        solved_doms = backtrack(doms, assigned_mask)
        if solved_doms is None:
            return None

        return {
            (r, c): MASK_TO_VALS[solved_doms[r * n + c]][0]
            for r in range(n)
            for c in range(n)
        }

    def count_solutions(self, limit=2, node_limit=None):
        """
        Count solutions up to `limit` using AC-3 + Line-GAC.
        Returns (count, hit_node_limit).
        If hit_node_limit is False and count == 1, uniqueness is 100% proven.
        """
        doms = self.init_doms[:]
        if not self._check_initial_board_consistent(doms):
            return 0, False
        if not self.ac3(doms):
            return 0, False

        n = self.n
        total_cells = n * n
        found = 0
        nodes = 0
        hit_limit = False

        def search(cur_doms):
            nonlocal found, nodes, hit_limit
            if found >= limit:
                return
            if node_limit is not None and nodes >= node_limit:
                hit_limit = True
                return
            nodes += 1

            # Pick unassigned cell with smallest domain > 1 (MRV)
            best_idx = -1
            best_size = n + 1
            for idx in range(total_cells):
                sz = BIT_COUNT[cur_doms[idx]]
                if sz == 0:
                    return
                if 1 < sz < best_size:
                    best_size = sz
                    best_idx = idx
                    if sz == 2:
                        break

            if best_idx == -1:
                if self._validate_doms_complete(cur_doms):
                    found += 1
                return

            for val in MASK_TO_VALS[cur_doms[best_idx]]:
                if found >= limit or hit_limit:
                    return
                next_doms = cur_doms[:]
                next_doms[best_idx] = 1 << (val - 1)
                if self.ac3(next_doms, seed_cells=(best_idx,)):
                    search(next_doms)

        search(doms)
        return found, hit_limit

    def solve(self):
        result = self.backtracking_search(use_forward_checking=True, use_ac3=False)
        if result is None:
            return None
        n = self.n
        board = [[0] * n for _ in range(n)]
        for (r, c), val in result.items():
            board[r][c] = val
        return board

    def get_stats(self):
        return {
            "nodes_explored": self.nodes_explored,
            "backtracks": self.backtracks,
        }

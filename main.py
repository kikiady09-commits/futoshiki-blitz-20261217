import os
import sys
from os import listdir, path

# Precomputed peers (same row/column) and units (rows + columns) per size.
PEERS = {}
UNITS = {}
for _n in range(4, 9):
    PEERS[_n] = [
        tuple(
            [_r * _n + j for j in range(_n) if j != _c]
            + [i * _n + _c for i in range(_n) if i != _r]
        )
        for _r in range(_n)
        for _c in range(_n)
    ]
    UNITS[_n] = (
        [tuple(_r * _n + j for j in range(_n)) for _r in range(_n)]
        + [tuple(i * _n + _c for i in range(_n)) for _c in range(_n)]
    )


def solve(n, grid, edges):
    """grid: list of n*n ints (0 = empty). edges: list of (a, b), a < b.
    Returns the solved grid as a list of n*n values."""
    full = (1 << (n + 1)) - 2  # bits 1..n
    masks = [full] * (n * n)
    for i, v in enumerate(grid):
        if v:
            masks[i] = 1 << v
    # Adjacency: adj[i] holds (j, 1) where i < j and (j, 0) where i > j.
    adj = [[] for _ in range(n * n)]
    for a, b in edges:
        adj[a].append((b, 1))
        adj[b].append((a, 0))
    adj = [tuple(x) for x in adj]
    peers = PEERS[n]
    units = UNITS[n]
    deg = [len(a) for a in adj]

    def propagate(m, queue):
        # queue is a stack of cells whose domain just shrank.
        inq = bytearray(n * n)
        for i in queue:
            inq[i] = 1
        while True:
            while queue:
                i = queue.pop()
                inq[i] = 0
                mi = m[i]
                if not mi:
                    return False
                if mi & (mi - 1) == 0:
                    # Singleton: its value leaves the row and column.
                    keep = ~mi
                    for j in peers[i]:
                        mj = m[j]
                        if mj & mi:
                            mj &= keep
                            if not mj:
                                return False
                            m[j] = mj
                            if not inq[j]:
                                inq[j] = 1
                                queue.append(j)
                # Inequality bounds through this cell, filled or not:
                # a < b means b keeps only values above min(a) and
                # a keeps only values below max(b).
                lo = (mi & -mi).bit_length() - 1
                hi = mi.bit_length() - 1
                for j, greater in adj[i]:
                    mj = m[j]
                    if greater:
                        nm = mj & ~((1 << (lo + 1)) - 1)
                    else:
                        nm = mj & ((1 << hi) - 1)
                    if nm != mj:
                        if not nm:
                            return False
                        m[j] = nm
                        if not inq[j]:
                            inq[j] = 1
                            queue.append(j)
            # Hidden singles: a value that fits in only one cell of a
            # row or column must go there; one that fits nowhere fails.
            placed = False
            for unit in units:
                once = 0
                twice = 0
                for i in unit:
                    mi = m[i]
                    twice |= once & mi
                    once |= mi
                if once != full:
                    return False
                singles = once & ~twice
                while singles:
                    bit = singles & -singles
                    singles ^= bit
                    for i in unit:
                        if m[i] & bit:
                            if m[i] != bit:
                                m[i] = bit
                                placed = True
                                if not inq[i]:
                                    inq[i] = 1
                                    queue.append(i)
                            break
            if not placed:
                return True

    def search(m):
        # Branch on the open cell with fewest values left (MRV);
        # ties go to the cell tied into the most inequalities.
        best = -1
        best_key = 99
        for i, mi in enumerate(m):
            c = mi.bit_count()
            if c > 1:
                key = c * 16 - deg[i]
                if key < best_key:
                    best_key = key
                    best = i
                    if c == 2 and deg[i] >= 4:
                        break
        if best < 0:
            return m
        rest = m[best]
        while rest:
            bit = rest & -rest
            rest ^= bit
            child = m[:]
            child[best] = bit
            if propagate(child, [best]):
                got = search(child)
                if got is not None:
                    return got
        return None

    seed = [i for i, v in enumerate(grid) if v]
    seen = bytearray(n * n)
    for i in seed:
        seen[i] = 1
    for a, b in edges:
        if not seen[a]:
            seen[a] = 1
            seed.append(a)
        if not seen[b]:
            seen[b] = 1
            seed.append(b)
    if not propagate(masks, seed):
        return grid
    solved = search(masks)
    return [mi.bit_length() - 1 for mi in solved]


def run(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    pos = 1
    out = []
    append = out.append
    for _ in range(nums[0]):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        grid = nums[pos:pos + n * n]
        pos += n * n
        edges = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            edges.append((r1 * n + c1, r2 * n + c2))
        solved = solve(n, grid, edges)
        for r in range(n):
            append(" ".join(map(str, solved[r * n:(r + 1) * n])))
    return "\n".join(out) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = []
    if path.isdir(in_dir):
        names = [f for f in listdir(in_dir) if f.endswith(".in")]
    if names:
        for name in names:
            with open(path.join(in_dir, name), "rb") as fh:
                result = run(fh.read())
            os.makedirs(out_dir, exist_ok=True)
            with open(path.join(out_dir, name[:-3] + ".out"), "w") as fh:
                fh.write(result)
    else:
        sys.stdout.write(run(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()

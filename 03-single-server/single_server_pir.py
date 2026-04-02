"""
Chapter 03 — Single-Server PIR (SimplePIR-inspired)

A toy implementation that captures the structural intuition of SimplePIR
without the full LWE noise machinery.

Real SimplePIR paper: https://eprint.iacr.org/2022/949
Real implementation:  https://github.com/henrycg/simplepir

Key idea:
  - Arrange the database as a sqrt(n) x sqrt(n) matrix
  - Client sends a query vector (encodes target column)
  - Server responds with a single vector (dot product with all rows)
  - Client extracts target row from response
  - Communication: O(sqrt(n)) instead of O(n)

NOTE: This toy skips LWE noise for clarity. The real scheme uses noisy
encodings so the server cannot reverse-engineer the query vector.
We'll mark where noise would be added with # [LWE: add noise here].
"""

import math
import random
import numpy as np


# ---------------------------------------------------------------------------
# Parameters
# ---------------------------------------------------------------------------

MODULUS = 2**32  # work in Z_{2^32} (mod arithmetic)


# ---------------------------------------------------------------------------
# Database as a 2D Matrix
# ---------------------------------------------------------------------------

def make_db_matrix(n: int, seed: int = 42) -> np.ndarray:
    """
    Create a sqrt(n) x sqrt(n) matrix of random 32-bit integers.

    This is the key structural move in SimplePIR: lay the flat database
    out as a square matrix so we can exploit matrix-vector products.

    DB[flat_index] == matrix[flat_index // cols][flat_index % cols]
    """
    side = math.isqrt(n)
    assert side * side == n, f"n must be a perfect square, got {n}"
    rng = np.random.default_rng(seed)
    return rng.integers(0, 2**16, size=(side, side), dtype=np.int64)
    # Using int64 to avoid overflow in matrix operations; mod applied throughout


def flat_index_to_rc(flat_index: int, cols: int) -> tuple[int, int]:
    return flat_index // cols, flat_index % cols


# ---------------------------------------------------------------------------
# Simplified PIR (no LWE noise — pedagogical)
# ---------------------------------------------------------------------------

class SimplePIRServer:
    """
    Server holds the database as a matrix.
    Answers queries with a single matrix-vector product.
    """

    def __init__(self, db_matrix: np.ndarray):
        self.db = db_matrix.copy()
        self.rows, self.cols = db_matrix.shape

    def answer(self, query_vector: np.ndarray) -> np.ndarray:
        """
        Compute D @ query_vector  (mod MODULUS).

        Each element of the result is the dot product of one row of D
        with the query vector. The client will extract its target row
        from this.

        Server compute: O(n)  (one matrix-vector multiply)
        Answer size:    O(sqrt(n))  (one vector of length rows)
        """
        assert len(query_vector) == self.cols
        result = self.db @ query_vector  # shape: (rows,)
        return result % MODULUS


class SimplePIRClient:
    """
    Client encodes target index as a unit vector for the column,
    then extracts the target row from the server's response.
    """

    def __init__(self, flat_index: int, db_size: int):
        self.flat_index = flat_index
        self.side = math.isqrt(db_size)
        self.target_row, self.target_col = flat_index_to_rc(flat_index, self.side)

    def make_query(self) -> np.ndarray:
        """
        Build a unit vector with 1 at target_col, 0 elsewhere.

        In real SimplePIR: this vector is LWE-encrypted.
        The server cannot learn target_col from the encrypted query.

        [LWE: add noise here] — e.g., query = A@r + e_col (mod q)
        where A is a public matrix, r is random, e_col is the unit vector
        """
        q = np.zeros(self.side, dtype=np.int64)
        q[self.target_col] = 1  # [LWE: this 1 would be masked by noise]
        return q

    def recover(self, answer: np.ndarray) -> int:
        """
        Extract DB[target_row, target_col] from the answer vector.

        In real SimplePIR: subtract the hint (H[target_row]) to cancel
        the LWE noise, then round to recover the plaintext value.

        Here: just read answer[target_row] directly.

        [LWE: result = round((answer[target_row] - hint[target_row]) / delta)]
        """
        return int(answer[self.target_row] % MODULUS)


def simple_pir(db_matrix: np.ndarray, flat_index: int) -> tuple[int, dict]:
    """Full SimplePIR protocol (toy version)."""
    n = db_matrix.size
    side = db_matrix.shape[0]

    server = SimplePIRServer(db_matrix)
    client = SimplePIRClient(flat_index, n)

    # Protocol
    query = client.make_query()         # client -> server: O(sqrt(n)) ints
    answer = server.answer(query)       # server -> client: O(sqrt(n)) ints
    result = client.recover(answer)

    costs = {
        "db_size_entries": n,
        "db_size_bytes": n * 4,
        "query_bytes": side * 8,        # sqrt(n) int64s
        "answer_bytes": side * 8,       # sqrt(n) int64s
        "total_comm_bytes": side * 16,  # query + answer
        "naive_comm_bytes": n * 4,
        "compression_ratio": (n * 4) / (side * 16),
    }

    return result, costs


# ---------------------------------------------------------------------------
# Show the privacy intuition (toy level)
# ---------------------------------------------------------------------------

def show_privacy_intuition(n: int = 16):
    """
    Demonstrate what the server sees: a query vector.
    In the toy (no noise): server CAN see which column was targeted.
    In real SimplePIR: query is LWE-encrypted, server learns nothing.
    """
    db = make_db_matrix(n)
    side = math.isqrt(n)

    print(f"\nPrivacy intuition (n={n}, side={side}):")
    for secret in [0, 5, 10, 15]:
        client = SimplePIRClient(secret, n)
        q = client.make_query()
        row, col = flat_index_to_rc(secret, side)
        print(f"  index={secret:>2} (row={row}, col={col}) | query vector: {q.tolist()}")

    print("  [Toy] Server sees which col is 1. Real LWE hides this.")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 65)
    print("Chapter 03 — Single-Server PIR (SimplePIR toy)")
    print("=" * 65)

    # --- Correctness ---
    print("\n1. Correctness check")
    print("-" * 40)
    n = 10000  # must be a perfect square
    db = make_db_matrix(n)
    for test_index in [0, 42, 5000, 9999]:
        row, col = flat_index_to_rc(test_index, math.isqrt(n))
        expected = int(db[row, col])
        value, _ = simple_pir(db, test_index)
        match = "✓" if value == expected else "✗ FAIL"
        print(f"   DB[{test_index:>5}] = {expected:>8} | PIR recovered: {value:>8}  {match}")

    # --- Privacy intuition ---
    show_privacy_intuition(n=16)

    # --- Cost comparison ---
    print("\n2. Communication cost: Naive vs Two-Server vs SimplePIR")
    print("-" * 70)
    print(f"{'n':>10} {'Naive (bytes)':>15} {'Two-Server (bytes)':>20} {'SimplePIR (bytes)':>18}")
    print("-" * 70)

    for n in [100, 10_000, 1_000_000, 100_000_000]:
        side = math.isqrt(n)
        if side * side != n:
            continue
        naive = n * 4
        two_server = (n // 8) * 2 + 8  # n bits per query, bit-packed, 2 queries + 2 answers
        simple = side * 16             # sqrt(n) ints up + sqrt(n) ints down
        print(f"{n:>10,} {naive:>15,} {two_server:>20,} {simple:>18,}")

    print("\nSimplePIR communication grows as O(sqrt(n)) — massive win for large DBs.")
    print("Trade-off: requires computational assumption (LWE hardness).")
    print("\nNext: Chapter 04 — Sharded PIR (multiple databases, genuine + decoy queries)")

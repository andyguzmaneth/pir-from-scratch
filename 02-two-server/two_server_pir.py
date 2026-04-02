"""
Chapter 02 — Two-Server PIR (Chor, Goldreich, Kushilevitz, Sudan — 1995)

The first non-trivial PIR scheme. No crypto required.
Two non-colluding servers. Perfect information-theoretic privacy.

Reference: https://dl.acm.org/doi/10.1145/293347.293350
"""

import random
import sys
import os
from functools import reduce
from operator import xor

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '01-naive'))
from naive_pir import make_database  # noqa: E402


# ---------------------------------------------------------------------------
# Core Protocol
# ---------------------------------------------------------------------------

def generate_queries(n: int, index: int, rng: random.Random) -> tuple[set, set]:
    """
    Generate two queries for a database of size n, targeting DB[index].

    Returns (query_1, query_2) where:
      - query_1 is a random subset S of {0, ..., n-1}
      - query_2 is S △ {index}  (symmetric difference)
    """
    # Random subset S
    S = {j for j in range(n) if rng.random() < 0.5}

    # S △ {index}: toggle index's membership
    if index in S:
        S2 = S - {index}
    else:
        S2 = S | {index}

    return S, S2


def server_answer(database: list[int], query: set) -> int:
    """
    Server computes XOR of database entries at all indices in the query set.

    This is O(n) server-side work — the server iterates over its database
    and XORs all entries whose index is in the query set.
    """
    if not query:
        return 0
    return reduce(xor, (database[j] for j in query), 0)


def client_recover(answer_1: int, answer_2: int) -> int:
    """
    Client recovers DB[index] by XORing the two server answers.

    answer_1 XOR answer_2 = (XOR of D[j] for j in S) XOR (XOR of D[j] for j in S △ {i})
                           = D[i]   (all other elements cancel)
    """
    return answer_1 ^ answer_2


def two_server_pir(database: list[int], index: int, seed: int = None) -> tuple[int, dict]:
    """
    Full two-server PIR protocol.

    Returns the retrieved value and a cost breakdown.
    """
    rng = random.Random(seed)
    n = len(database)

    # Client: generate queries
    q1, q2 = generate_queries(n, index, rng)

    # Server 1 and Server 2 answer independently (they never talk to each other)
    a1 = server_answer(database, q1)
    a2 = server_answer(database, q2)

    # Client recovers
    result = client_recover(a1, a2)

    # Cost analysis
    # Each query is a subset — represented as a bit-vector of length n
    # (1 bit per database entry: "is this index in the query set?")
    query_bits = n  # bits per query
    costs = {
        "db_size_entries": n,
        "db_size_bytes": n * 4,
        "query_bits": query_bits * 2,  # two queries sent
        "query_bytes": (query_bits * 2 + 7) // 8,
        "answer_bytes": 4 * 2,  # two 32-bit answers
        "total_comm_bytes": (query_bits * 2 + 7) // 8 + 8,
        "overhead_ratio": ((query_bits * 2 + 7) // 8 + 8) / 4,  # vs. 1 entry
    }

    return result, costs


# ---------------------------------------------------------------------------
# Collision Check: What happens if servers collude?
# ---------------------------------------------------------------------------

def colluding_servers_attack(q1: set, q2: set) -> set:
    """
    If servers collude, they share their queries.
    Symmetric difference reveals exactly the queried index.

    q1 △ q2 = (S) △ (S △ {i}) = {i}
    """
    return q1.symmetric_difference(q2)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 65)
    print("Chapter 02 — Two-Server PIR: Chor et al. 1995")
    print("=" * 65)

    # --- Correctness check ---
    print("\n1. Correctness check")
    print("-" * 40)
    db = make_database(1000)
    for test_index in [0, 42, 500, 999]:
        value, _ = two_server_pir(db, test_index, seed=test_index)
        match = "✓" if value == db[test_index] else "✗ FAIL"
        print(f"   DB[{test_index:>4}] = {db[test_index]:>12} | PIR recovered: {value:>12}  {match}")

    # --- Privacy demonstration ---
    print("\n2. Privacy: what does each server see?")
    print("-" * 40)
    rng = random.Random(99)
    n, secret = 16, 7
    small_db = make_database(n)
    q1, q2 = generate_queries(n, secret, rng)
    print(f"   Secret index: {secret}")
    print(f"   DB (size {n}): {list(range(n))}")
    print(f"   S  (query 1):  {sorted(q1)}")
    print(f"   S△i (query 2): {sorted(q2)}")
    print(f"   From server 1's view: a random subset. Zero info about {secret}.")
    print(f"   From server 2's view: also a random subset. Zero info about {secret}.")

    # --- Collusion attack ---
    print("\n3. What if servers collude? (breaking non-collusion assumption)")
    print("-" * 40)
    leaked = colluding_servers_attack(q1, q2)
    print(f"   q1 △ q2 = {sorted(leaked)}  ← reveals the secret index exactly")
    assert leaked == {secret}, "Collusion attack failed — check the logic"
    print(f"   Secret was {secret}. Colluding servers learn it perfectly.")

    # --- Cost comparison ---
    print("\n4. Cost vs. Naive PIR")
    print("-" * 65)
    print(f"{'DB entries':>15} {'DB size':>10} {'Naive comm':>12} {'2-server comm':>15} {'Ratio':>8}")
    print("-" * 65)

    sizes = [100, 1_000, 10_000, 100_000, 1_000_000]
    for n in sizes:
        db = make_database(n, seed=0)
        _, costs = two_server_pir(db, index=0)
        naive_bytes = n * 4
        two_server_bytes = costs["total_comm_bytes"]
        ratio = naive_bytes / two_server_bytes
        print(
            f"{n:>15,} {naive_bytes/1e3:>8.1f}KB "
            f"{naive_bytes/1e3:>10.1f}KB "
            f"{two_server_bytes/1e3:>13.1f}KB "
            f"{ratio:>7.1f}x"
        )

    print("\nNote: With bit-packing, the two queries are each n bits = n/8 bytes.")
    print("We're sending the query description, not the database. That's the win.")
    print("\nLimitation: still O(n) communication in bits. Can we do better?")
    print("Yes — with computational assumptions. See Chapter 03.")

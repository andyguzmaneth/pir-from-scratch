"""
Chapter 01 — Naive PIR

The simplest possible solution: download the entire database.
Trivially private. Trivially impractical.

This file establishes our baseline and defines the interface
that all subsequent PIR schemes will implement.
"""

import random
import sys


# ---------------------------------------------------------------------------
# Database
# A database is just a list of integers (could be balances, state hashes, etc.)
# In real Ethereum context: each entry could be an account balance or storage slot.
# ---------------------------------------------------------------------------

def make_database(n: int, seed: int = 42) -> list[int]:
    """Create a database of n random entries (simulating Ethereum state)."""
    rng = random.Random(seed)
    return [rng.randint(0, 2**32 - 1) for _ in range(n)]


# ---------------------------------------------------------------------------
# Naive PIR Protocol
# ---------------------------------------------------------------------------

class NaivePIRServer:
    """Server that just returns everything when asked."""

    def __init__(self, database: list[int]):
        self.db = database
        self.n = len(database)

    def answer(self, query: str) -> list[int]:
        # query is ignored — we return everything regardless
        assert query == "give_me_everything"
        return self.db.copy()  # server sends entire database

    @property
    def bytes_sent(self) -> int:
        return self.n * 4  # 4 bytes per int


class NaivePIRClient:
    """Client that downloads everything and picks the entry it wants."""

    def __init__(self, index: int, db_size: int):
        self.index = index  # the secret index we want
        self.db_size = db_size
        self.bytes_received = 0

    def query(self) -> str:
        return "give_me_everything"

    def recover(self, answer: list[int]) -> int:
        self.bytes_received = len(answer) * 4
        return answer[self.index]


def naive_pir(database: list[int], index: int) -> tuple[int, dict]:
    """
    Run the naive PIR protocol.

    Returns the retrieved value and a cost breakdown.
    """
    server = NaivePIRServer(database)
    client = NaivePIRClient(index, len(database))

    # Protocol
    q = client.query()
    answer = server.answer(q)
    result = client.recover(answer)

    costs = {
        "db_size_entries": len(database),
        "db_size_bytes": len(database) * 4,
        "bytes_communicated": client.bytes_received,
        "overhead_ratio": client.bytes_received / 4,  # vs. ideal (1 entry)
    }

    return result, costs


# ---------------------------------------------------------------------------
# Main: show why naive PIR doesn't scale
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 60)
    print("Chapter 01 — Naive PIR: Baseline Cost Analysis")
    print("=" * 60)

    # Show correctness
    db = make_database(100)
    secret_index = 42
    value, costs = naive_pir(db, secret_index)
    assert value == db[secret_index], "Correctness check failed!"
    print(f"\nCorrectness check: DB[{secret_index}] = {value}  ✓")

    # Show cost scaling
    print("\nCost scaling as database grows:\n")
    print(f"{'DB entries':>15} {'DB size':>12} {'Bytes sent':>12} {'Overhead':>12}")
    print("-" * 55)

    sizes = [100, 1_000, 10_000, 100_000, 1_000_000, 10_000_000]
    for n in sizes:
        db = make_database(n)
        _, costs = naive_pir(db, index=0)
        db_mb = costs["db_size_bytes"] / 1e6
        sent_mb = costs["bytes_communicated"] / 1e6
        print(
            f"{n:>15,} {db_mb:>10.2f}MB {sent_mb:>10.2f}MB {costs['overhead_ratio']:>10.0f}x"
        )

    print("\nEthereum context:")
    print("  Full state: ~100GB+")
    print("  'Express' slice (recent 128 blocks): ~few hundred MB")
    print("  Even the Express slice is too large to download every query.")
    print("\nNext: Chapter 02 — Two-Server PIR (sub-linear communication!)")

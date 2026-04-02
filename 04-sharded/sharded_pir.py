"""
Chapter 04 — Sharded PIR

Demonstrates the core idea from the ethresear.ch proposal:
  https://ethresear.ch/t/sharded-pir-design-for-the-ethereum-state/24552

Key concept: split Ethereum state into slices, each with its own PIR scheme.
Send genuine query to one slice + decoy queries to all others.
Server learns nothing about which slice (or which index within it) was queried.

We use our toy two-server PIR from chapter 02 for all slices here.
In practice, each slice would use the optimal scheme for its characteristics.
"""

import math
import random
import sys
import os
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '01-naive'))
from naive_pir import make_database


# ---------------------------------------------------------------------------
# Ethereum State Slices
# Sizes are simplified for this toy — real sizes are much larger.
# The proportions roughly reflect the actual Ethereum state profile.
# ---------------------------------------------------------------------------

SLICES = [
    {
        "name": "Express",
        "description": "Latest 128 blocks + hot account state",
        "simulated_size": 256,     # entries (toy; real ~millions)
        "update_freq": "every block (12s)",
        "real_size_est": "~500MB",
        "recommended_scheme": "YPIR / InsPIRe (client-stateless)",
    },
    {
        "name": "Fresh",
        "description": "Active accounts & recent storage",
        "simulated_size": 1024,
        "update_freq": "frequent",
        "real_size_est": "~5GB",
        "recommended_scheme": "SimplePIR + sidecar",
    },
    {
        "name": "Medium",
        "description": "Less-active accounts, older storage slots",
        "simulated_size": 4096,
        "update_freq": "moderate",
        "real_size_est": "~50GB",
        "recommended_scheme": "SimplePIR",
    },
    {
        "name": "Large",
        "description": "Historical account state snapshots",
        "simulated_size": 256,
        "update_freq": "low",
        "real_size_est": "~500GB",
        "recommended_scheme": "DoublePIR",
    },
    {
        "name": "Huge",
        "description": "Full state history (append-only)",
        "simulated_size": 256,
        "update_freq": "append-only",
        "real_size_est": "~5TB",
        "recommended_scheme": "SimplePIR (hint cached)",
    },
    {
        "name": "Archival",
        "description": "Complete historical snapshots",
        "simulated_size": 256,
        "update_freq": "append-only",
        "real_size_est": "~multi-TB",
        "recommended_scheme": "SimplePIR (hint cached)",
    },
]


# ---------------------------------------------------------------------------
# Two-Server PIR (from chapter 02, self-contained here)
# ---------------------------------------------------------------------------

def pir_query(database: list[int], index: int, rng: random.Random) -> int:
    """
    Perform a PIR query using the two-server XOR scheme.
    Returns DB[index] without the server learning index.
    """
    from functools import reduce
    from operator import xor

    n = len(database)

    # Generate S and S △ {index}
    S = {j for j in range(n) if rng.random() < 0.5}
    S2 = S | {index} if index not in S else S - {index}

    # Server answers
    a1 = reduce(xor, (database[j] for j in S), 0)
    a2 = reduce(xor, (database[j] for j in S2), 0)

    return a1 ^ a2


def pir_decoy_query(database: list[int], rng: random.Random) -> int:
    """
    Perform a decoy PIR query: genuine protocol, but we don't care about the answer.
    The server sees an indistinguishable query.
    """
    fake_index = rng.randint(0, len(database) - 1)
    return pir_query(database, fake_index, rng)


# ---------------------------------------------------------------------------
# Sharded PIR: the full pipeline
# ---------------------------------------------------------------------------

class EthereumStateShard:
    """Simulates one slice of Ethereum state."""

    def __init__(self, config: dict, seed: int):
        self.name = config["name"]
        self.description = config["description"]
        self.size = config["simulated_size"]
        self.real_size = config["real_size_est"]
        self.scheme = config["recommended_scheme"]
        self.db = make_database(self.size, seed=seed)

    def __repr__(self):
        return f"Shard({self.name}, n={self.size})"


def sharded_pir_query(
    shards: list[EthereumStateShard],
    target_shard_index: int,
    target_entry_index: int,
    rng: random.Random,
) -> tuple[int, dict]:
    """
    Query the sharded Ethereum state.

    - target_shard_index: which shard has the data we want
    - target_entry_index: which entry within that shard

    Sends:
    - 1 genuine PIR query to the target shard
    - k-1 decoy PIR queries to all other shards

    The server (or observer) sees k simultaneous queries and cannot
    determine which is the genuine one.
    """
    results = {}
    query_log = []

    start = time.perf_counter()

    for i, shard in enumerate(shards):
        if i == target_shard_index:
            # Genuine query
            value = pir_query(shard.db, target_entry_index, rng)
            results[shard.name] = value
            query_log.append({"shard": shard.name, "type": "GENUINE (hidden from server)"})
        else:
            # Decoy query — indistinguishable from genuine
            _ = pir_decoy_query(shard.db, rng)
            query_log.append({"shard": shard.name, "type": "decoy  (hidden from server)"})

    elapsed_ms = (time.perf_counter() - start) * 1000

    return results[shards[target_shard_index].name], {
        "query_log": query_log,
        "elapsed_ms": elapsed_ms,
        "total_shards_queried": len(shards),
        "genuine_shard": shards[target_shard_index].name,
        "target_entry": target_entry_index,
    }


# ---------------------------------------------------------------------------
# Sidecar pattern demo
# ---------------------------------------------------------------------------

class Sidecar:
    """
    Handles entries changed since last main-DB snapshot.

    When an account is updated, it goes into the sidecar.
    Client queries both main DB and sidecar; sidecar wins on conflict.
    """

    def __init__(self):
        self.updates: dict[int, int] = {}

    def update(self, index: int, new_value: int):
        self.updates[index] = new_value

    def query(self, index: int) -> int | None:
        return self.updates.get(index, None)

    def fold_into(self, main_db: list[int]) -> list[int]:
        """Periodic merge: fold sidecar into main DB, reset sidecar."""
        new_db = main_db.copy()
        for idx, val in self.updates.items():
            new_db[idx] = val
        self.updates.clear()
        return new_db


def demo_sidecar(shard: EthereumStateShard, rng: random.Random):
    """Show the sidecar pattern handling DB updates."""
    sidecar = Sidecar()

    # Simulate an account balance update
    updated_index = 50
    new_value = 999_999

    print(f"\n  Sidecar demo on '{shard.name}' shard:")
    print(f"  Before update: DB[{updated_index}] = {shard.db[updated_index]}")
    sidecar.update(updated_index, new_value)
    print(f"  Update pushed to sidecar: DB[{updated_index}] = {new_value}")

    # Client queries: check sidecar first, then main DB
    sidecar_result = sidecar.query(updated_index)
    main_result = pir_query(shard.db, updated_index, rng)
    final = sidecar_result if sidecar_result is not None else main_result
    print(f"  Sidecar answer: {sidecar_result}  |  Main DB PIR answer: {main_result}  |  Final: {final}")

    # Periodic fold
    shard.db = sidecar.fold_into(shard.db)
    print(f"  After fold: DB[{updated_index}] = {shard.db[updated_index]}  (sidecar cleared)")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 70)
    print("Chapter 04 — Sharded PIR: Ethereum State Query")
    print("=" * 70)

    rng = random.Random(42)

    # Initialize all shards
    shards = [EthereumStateShard(cfg, seed=i) for i, cfg in enumerate(SLICES)]

    print("\n1. Ethereum state shard overview")
    print("-" * 70)
    print(f"  {'Shard':<12} {'Toy size':>10} {'Real size est.':>16}  Scheme")
    print(f"  {'-'*12} {'-'*10} {'-'*16}  {'-'*30}")
    for s in shards:
        print(f"  {s.name:<12} {s.size:>10,} {s.real_size:>16}  {s.scheme}")

    # --- Full sharded PIR query ---
    print("\n2. Sharded PIR query")
    print("-" * 70)
    print("  Goal: retrieve DB['Express'][42] without server knowing:")
    print("    - which shard we wanted")
    print("    - which entry within that shard")

    target_shard = 0   # Express
    target_entry = 42
    expected = shards[target_shard].db[target_entry]

    value, info = sharded_pir_query(shards, target_shard, target_entry, rng)

    print(f"\n  Query log (server sees all of these — cannot tell which is genuine):")
    for entry in info["query_log"]:
        marker = "  <-- genuine" if "GENUINE" in entry["type"] else ""
        # Only show the 'genuine' label in our output (server never sees this)
        print(f"    [{entry['shard']:<12}] {entry['type']}{marker}")

    print(f"\n  Expected DB[Express][{target_entry}]:  {expected}")
    print(f"  PIR recovered:                      {value}")
    match = "✓ Correct" if value == expected else "✗ FAIL"
    print(f"  Result: {match}")
    print(f"  Time: {info['elapsed_ms']:.2f}ms (toy; real schemes add crypto overhead)")

    # --- Privacy guarantee ---
    print("\n3. Privacy guarantee")
    print("-" * 70)
    print("  Server's view: k simultaneous queries, one per shard.")
    print("  Each query is a valid PIR query — statistically identical to a decoy.")
    print("  Server cannot determine:")
    print("    - which shard the genuine query targeted")
    print("    - which entry within the genuine shard was requested")
    print("  This is equivalent to querying a single monolithic database.")

    # --- Sidecar pattern ---
    print("\n4. Sidecar pattern (handling updates)")
    print("-" * 70)
    demo_sidecar(shards[0], rng)

    # --- Timing side-channel note ---
    print("\n5. Timing side-channel")
    print("-" * 70)
    print("  Different shard sizes produce different response times.")
    print("  A passive observer could infer which shard got the genuine query.")
    print("  Mitigations: Tor/mixnet at network layer, or pad all responses to same size.")
    print("\nNext: Chapter 05 — Ethereum Context (connecting to the full proposal)")

"""
Chapter 05 — Ethereum Context

Connects our PIR toy implementations to the real-world problem of
private Ethereum state reads.

Two key demos:
  1. Merkle proof overhead — why fetching a balance is 40-150x more data than
     the balance itself (from Section 8.1 of the ethresear.ch proposal)

  2. RPC-to-PIR mapping — how standard Ethereum JSON-RPC calls map to
     the sharded PIR system (from Section 7 of the proposal)

Reference: https://ethresear.ch/t/sharded-pir-design-for-the-ethereum-state/24552
"""

import math
import random
from dataclasses import dataclass


# ---------------------------------------------------------------------------
# 1. Merkle Proof Overhead
#
# Ethereum stores state in a Merkle Patricia Trie (MPT).
# To verify a value, you need the full proof: one sibling node per trie level.
# This multiplies the data you need to PIR-fetch.
# ---------------------------------------------------------------------------

@dataclass
class TrieParams:
    """Parameters for a Merkle trie structure."""
    name: str
    levels: int           # depth of the trie
    siblings_per_level: int  # siblings needed at each level for proof
    value_size_bytes: int    # the actual value we want (e.g. 32 bytes for a balance)
    node_size_bytes: int     # size of one trie node


def merkle_overhead(params: TrieParams) -> dict:
    """
    Calculate how much extra data must be PIR-fetched to get a Merkle proof.

    To retrieve value V with a proof:
      - Fetch V itself: 1 query
      - Fetch siblings at each level: levels * siblings_per_level queries
      - Total entries fetched: 1 + levels * siblings_per_level

    Overhead ratio = total / 1
    """
    proof_nodes = params.levels * params.siblings_per_level
    total_nodes = 1 + proof_nodes
    total_bytes = params.value_size_bytes + proof_nodes * params.node_size_bytes
    value_bytes = params.value_size_bytes

    return {
        "proof_nodes": proof_nodes,
        "total_nodes": total_nodes,
        "overhead_ratio": total_nodes,
        "value_bytes": value_bytes,
        "proof_bytes": proof_nodes * params.node_size_bytes,
        "total_bytes": total_bytes,
        "byte_overhead_ratio": total_bytes / value_bytes,
    }


# Trie configurations from Section 8.1 of the proposal
TRIE_CONFIGS = [
    TrieParams(
        name="UBT (Unbalanced Binary Tree)",
        levels=40,               # ~40 levels for 2^40 leaves
        siblings_per_level=1,    # binary tree: 1 sibling per level
        value_size_bytes=32,     # 256-bit account hash
        node_size_bytes=64,      # two 32-byte child hashes per node
    ),
    TrieParams(
        name="MPT (Merkle Patricia Trie)",
        levels=10,               # hex trie: ~10 levels for 256-bit keys (10 nibbles avg depth)
        siblings_per_level=15,   # 16-ary trie: 15 siblings per node
        value_size_bytes=32,
        node_size_bytes=64,
    ),
]


# ---------------------------------------------------------------------------
# 2. RPC-to-PIR Mapping
#
# Standard Ethereum RPC calls, mapped to which shard they'd hit
# and what the PIR overhead looks like.
# ---------------------------------------------------------------------------

SHARD_LOOKUP = {
    "Express": "Latest 128 blocks + hot accounts (~500MB)",
    "Fresh":   "Active accounts & recent storage (~5GB)",
    "Medium":  "Less-active accounts (~50GB)",
    "Large":   "Historical snapshots (~500GB)",
    "Huge":    "Full state history (~5TB)",
    "Archival":"Complete historical archive (~multi-TB)",
}

RPC_MAPPINGS = [
    {
        "rpc_call": "eth_getBalance(addr, 'latest')",
        "target_shard": "Express",
        "pir_query_type": "single entry + Merkle proof",
        "notes": "Hot path. Express slice optimized for low latency.",
    },
    {
        "rpc_call": "eth_getBalance(addr, block_N)",
        "target_shard": "Archival",
        "pir_query_type": "single entry + Merkle proof",
        "notes": "Historical. Archival slice. Hint pre-generated at snapshot.",
    },
    {
        "rpc_call": "eth_getTransactionByHash(txhash)",
        "target_shard": "Fresh/Huge",
        "pir_query_type": "single entry, no Merkle proof needed",
        "notes": "Transactions are append-only. No update problem.",
    },
    {
        "rpc_call": "eth_getStorageAt(addr, slot, 'latest')",
        "target_shard": "Fresh",
        "pir_query_type": "single entry + Merkle proof",
        "notes": "Contract storage. Mutable. Sidecar needed for recent updates.",
    },
    {
        "rpc_call": "eth_getBlockByNumber(N)",
        "target_shard": "Huge/Archival",
        "pir_query_type": "single entry, no Merkle proof",
        "notes": "Blocks are immutable once finalized.",
    },
]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 70)
    print("Chapter 05 — Ethereum Context")
    print("=" * 70)

    # --- Merkle overhead analysis ---
    print("\n1. Merkle Proof Overhead (Section 8.1 of the proposal)")
    print("-" * 70)
    print("  To verify an Ethereum value, you need a full Merkle proof.")
    print("  Each sibling node in the proof must also be PIR-fetched.\n")

    for cfg in TRIE_CONFIGS:
        result = merkle_overhead(cfg)
        print(f"  {cfg.name}")
        print(f"    Trie depth:        {cfg.levels} levels")
        print(f"    Siblings/level:    {cfg.siblings_per_level}")
        print(f"    Proof nodes:       {result['proof_nodes']}")
        print(f"    Node overhead:     ~{result['overhead_ratio']}x   (proposal says ~{40 if 'UBT' in cfg.name else 150}x)")
        print(f"    Byte overhead:     ~{result['byte_overhead_ratio']:.0f}x")
        print()

    print("  Key insight: the Merkle proof DOMINATES the PIR cost,")
    print("  not the value itself. Reducing proof size is a major open problem.")
    print()
    print("  Proposed solution (Section 8.2): replace MPT with UBT whose equivalence")
    print("  to canonical MPT is proven via a public zkVM proof.")
    print(f"    UBT overhead (~40x) vs MPT overhead (~150x) = {150/40:.1f}x improvement")

    # --- RPC-to-PIR mapping ---
    print("\n2. Standard RPC → Sharded PIR Mapping (Section 7)")
    print("-" * 70)
    print("  Every Ethereum RPC call can be routed to the appropriate shard.\n")

    for m in RPC_MAPPINGS:
        print(f"  {m['rpc_call']}")
        print(f"    Shard:  {m['target_shard']:<12}  ({SHARD_LOOKUP.get(m['target_shard'].split('/')[0], '?')})")
        print(f"    Query:  {m['pir_query_type']}")
        print(f"    Note:   {m['notes']}")
        print()

    # --- Open questions ---
    print("3. Open Research Questions (Section 8)")
    print("-" * 70)
    questions = [
        ("Efficient DEPIR", "Sublinear server compute. Would eliminate multi-scheme sharding."),
        ("UBT zkVM proof", "Verify MPT → UBT equivalence. Cuts Merkle overhead 3.75x."),
        ("Delegated hint gen", "Let servers generate client hints (via FHE/MPC). Enables mobile wallets."),
        ("Slice-standardization EIP", "weikengchen: make slice definitions an EIP for shared toolchain."),
        ("Real slice size data", "Characterize actual Ethereum state by slice. Validate scheme selection."),
    ]
    for i, (title, desc) in enumerate(questions, 1):
        print(f"  {i}. {title}")
        print(f"     {desc}")
    print()
    print("  The EIP contribution and slice-size characterization are")
    print("  the most immediately actionable for a non-cryptographer contributor.")

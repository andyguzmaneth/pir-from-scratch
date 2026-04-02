# Chapter 05 — Ethereum Context

## What We've Built

| Chapter | Protocol | Communication | Servers | Assumptions |
|---------|---------|---------------|---------|-------------|
| 01 | Naive | O(n) | 1 | None |
| 02 | Two-Server XOR | O(n) bits | 2 | Non-collusion |
| 03 | SimplePIR | O(√n) | 1 | LWE |
| 04 | Sharded | O(√n) per slice | 1 per slice | LWE |

## The Ethresear.ch Proposal

Ali Atiia & Keewoo Lee's [Sharded PIR Design for Ethereum State](https://ethresear.ch/t/sharded-pir-design-for-the-ethereum-state/24552) proposes exactly what we've been building toward, with production-level detail.

Their key additions beyond our toy:

### Scheme Selection Decision Tree
Not all slices use SimplePIR. The choice depends on:
- DB size
- Update frequency (churn ratio)
- Latency sensitivity
- Client resource constraints (mobile vs. desktop)

### Merkle Proof Integration (Section 8.1)
Retrieving an account balance isn't just fetching one DB entry — you need to fetch and verify a Merkle proof (the path through the state trie confirming the value).

**Overhead analysis:**
- UBT (Unbalanced Binary Tree): ~40x blowup (40 levels × 1 sibling per level)
- MPT (Merkle Patricia Trie, Ethereum's native format): ~150x blowup (10 levels × 15 siblings per level)

This is a significant open research problem. Our `ethereum_context.py` demo measures this overhead concretely.

### Verifiable UBT (Section 8.2)
Replace the MPT with a UBT whose equivalence to the canonical MPT is proven via a zkVM proof. This reduces the Merkle blowup while maintaining verifiability.

### Open Questions (from Section 8)

| Question | What it would unlock |
|---------|---------------------|
| Efficient DEPIR | Eliminate multi-scheme sharding entirely |
| Delegated hint generation | Resource-constrained clients (mobile wallets) |
| Efficient UBT zkVM proof | Reduce Merkle overhead from 150x to ~40x |
| EIP for slice standardization | Shared toolchain across wallet implementations |

## What You Can Contribute

From your position as PSE CTO:

1. **Run the Merkle overhead benchmark** (`python ethereum_context.py`) — validate/extend the numbers in section 8.1
2. **Draft the slice-standardization EIP** — weikengchen suggested this directly in their reply
3. **Build the sidecar prototype** — integrating with an actual Ethereum node (geth/reth)
4. **Characterize real slice sizes** — pull actual state data to validate the slice size estimates

## Run It

```bash
python ethereum_context.py
```

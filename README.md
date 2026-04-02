# PIR From Scratch

A ground-up, tutorial-style implementation of **Private Information Retrieval (PIR)** — motivated by the problem of reading Ethereum state without revealing what you're looking for.

## The Problem

When you check your ETH balance, your wallet asks a remote server: *"What is the state at address 0x1234...?"*

The server now knows your address. This leaks:
- That you own this address
- When you're checking it (before a transaction, after news, etc.)
- Patterns across queries over time

**PIR** is a cryptographic protocol that lets a client retrieve a database entry without the server learning which entry was fetched.

## Learning Path

Work through these in order. Each chapter builds on the last.

| Chapter | Concept | Key Insight |
|---------|---------|-------------|
| [01 — Naive PIR](01-naive/) | Download everything | The trivially correct solution. Sets the baseline. |
| [02 — Two-Server PIR](02-two-server/) | XOR secret sharing | No crypto needed. Two non-colluding servers. Elegant. |
| [03 — Single-Server PIR](03-single-server/) | LWE-based (SimplePIR) | One server. Needs lattice crypto. Real-world practical. |
| [04 — Sharded PIR](04-sharded/) | Slice + decoy queries | How to handle heterogeneous databases efficiently. |
| [05 — Ethereum Context](05-ethereum-context/) | Applied to chain state | Connects to the [sharded PIR proposal](https://ethresear.ch/t/sharded-pir-design-for-the-ethereum-state/24552) by Ali Atiia & Keewoo Lee. |

## Prerequisites

- Python 3.10+
- `numpy` (`pip install numpy`)
- No other dependencies until chapter 03

## Background Reading

- [A Gentle Introduction to PIR](https://blintzbase.com/posts/pir-and-fss-from-scratch/) — start here
- [Chor et al. 1995](https://dl.acm.org/doi/10.1145/293347.293350) — the original 2-server scheme
- [SimplePIR paper](https://eprint.iacr.org/2022/949) — the most practical single-server scheme today
- [Sharded PIR for Ethereum State](https://ethresear.ch/t/sharded-pir-design-for-the-ethereum-state/24552) — what this repo builds toward

## Why This Repo Exists

This is a learning-by-building exercise. The goal is not production code — it's intuition. Each implementation is intentionally minimal and annotated.

If something breaks in an instructive way, that's the point.

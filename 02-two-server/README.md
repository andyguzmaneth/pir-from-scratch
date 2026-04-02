# Chapter 02 — Two-Server PIR (Chor et al., 1995)

## The Key Idea

What if we have two servers that **don't talk to each other**?

A client can split its query into two parts — each part reveals nothing about `i` on its own. Each server answers its part. The client combines the answers to get `D[i]`.

This requires **no cryptography**. Just XOR and set theory.

## The Protocol

Let `D` be a database of `n` bits (we'll generalize to larger entries after).

The client wants `D[i]`.

**Step 1 — Client generates a random set:**

Pick a random subset `S ⊆ {0, 1, ..., n-1}`.

**Step 2 — Client creates two queries:**

```
query_1 = S
query_2 = S △ {i}     (symmetric difference: S XOR'd with the single element i)
```

If `i ∉ S`: query_2 = S ∪ {i}
If `i ∈ S`: query_2 = S \ {i}

**Step 3 — Each server computes XOR of its subset:**

```
answer_1 = XOR of D[j] for all j in S
answer_2 = XOR of D[j] for all j in S △ {i}
```

**Step 4 — Client recovers:**

```
result = answer_1 XOR answer_2
```

## Why This Works

XOR is self-inverse. The difference between `S` and `S △ {i}` is exactly `{i}`.

```
answer_1 XOR answer_2
= (XOR of D[j] for j in S) XOR (XOR of D[j] for j in S △ {i})
= D[i]
```

All elements that appear in both sets cancel out. Only `D[i]` remains.

## Why It's Private

Each server sees only one query:
- Server 1 sees `S`: a uniformly random subset of `{0,...,n-1}`
- Server 2 sees `S △ {i}`: also a uniformly random subset (because `S` was random)

From either server's perspective, the query looks identical regardless of which `i` the client wants. **Perfect information-theoretic privacy.**

The catch: if the two servers **collude** (share their queries), they can compute `S △ (S △ {i}) = {i}` and learn exactly what was requested. Non-collusion is the trust assumption.

## Generalizing to Multi-Bit Entries

The above works for bit databases. For entries of `b` bits (e.g., a 32-byte Ethereum value):

- Each server returns an XOR of `b`-bit strings instead of single bits
- The math is identical — XOR works bitwise over any width

## Cost

| Metric | Naive PIR | Two-Server PIR |
|--------|-----------|----------------|
| Communication | O(n) | O(√n) with optimizations, O(n/8) basic |
| Server compute | O(n) | O(n) |
| Servers required | 1 | 2 (non-colluding) |
| Crypto assumptions | None | None |
| Privacy | Perfect | Perfect (under non-collusion) |

The basic scheme sends `n` bits (as a set indicator vector), but this can be compressed. With cover-code optimizations, communication drops to `O(n^(1/3))`. The key win is already visible: we went from downloading the database to sending a short description of a random set.

## Run It

```bash
python two_server_pir.py
```

Try increasing `n` and watching communication cost stay sub-linear vs. database size.

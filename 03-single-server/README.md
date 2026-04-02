# Chapter 03 — Single-Server PIR (SimplePIR)

## The Constraint

With a single server and no computational assumptions, PIR requires O(n) communication — the client must effectively download the whole database. Chor et al. proved this lower bound in 1995.

But with **computational hardness assumptions**, we can do better with just one server.

## The Tool: Learning With Errors (LWE)

LWE is a lattice-based hardness assumption. Informally:

Given a matrix `A` and a vector `b = A·s + e` (where `s` is a secret and `e` is small noise), it's computationally hard to recover `s`.

This is the foundation of most post-quantum cryptography (Kyber, Dilithium, etc.) and powers single-server PIR schemes including SimplePIR.

We won't prove security here — just use the structure.

## SimplePIR: The Idea

Reference: [SimplePIR (Henzinger et al., 2022)](https://eprint.iacr.org/2022/949)

**Setup:** Arrange the `n`-entry database as a `√n × √n` matrix `D`.

```
D = [
  D[0,0]   D[0,1]  ...  D[0,√n]
  D[1,0]   D[1,1]  ...  D[1,√n]
  ...
  D[√n,0]  D[√n,1] ...  D[√n,√n]
]
```

To retrieve entry at `(row, col)`:

**Offline phase (hint download):**

Client downloads `H = A · D` — a compressed summary of the database. This is O(√n) per column and happens once, amortized across many queries.

**Online phase (per query):**

1. Client creates a unit vector `e_col` with 1 at position `col`, 0 elsewhere
2. Client encrypts it under LWE: sends `q = A·r + e_col` (noisy encoding)
3. Server computes `ans = D · q` (one matrix-vector product)
4. Client recovers `D[row, col]` using the hint and the answer

**Key insight:** The server computes one matrix-vector product — O(√n) work per query, not O(n). The client never reveals which row OR column it wants.

## Cost

| Metric | Naive | Two-Server | SimplePIR |
|--------|-------|-----------|-----------|
| Servers | 1 | 2 | 1 |
| Communication | O(n) | O(n) bits | O(√n) |
| Server compute | O(n) | O(n) | O(n) |
| Crypto assumption | None | None | LWE |
| Trust model | N/A | Non-collusion | Computational |

## Our Toy Implementation

We implement a **simplified version** that captures the structure without the full LWE machinery:

- We use a modular arithmetic lattice (no noise, for clarity)
- The real scheme adds small error terms — we'll note where
- This builds the mental model; the real implementation uses [this library](https://github.com/henrycg/simplepir)

## Run It

```bash
pip install numpy
python single_server_pir.py
```

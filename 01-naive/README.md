# Chapter 01 — Naive PIR

## The Setup

A database `D` is an array of `n` entries. Each entry is a record (a balance, a transaction, a contract state). A client wants entry `D[i]` without the server learning `i`.

**Naive solution:** download the entire database. The server sees a full-download request — it learns nothing about which entry you care about.

```
Client                          Server
  |                               |
  |  "give me everything"  -----> |
  |  <---- D[0], D[1], ..., D[n] |
  |                               |
  picks D[i] locally
```

This is **trivially private** — and trivially impractical.

## Cost

| Metric | Naive PIR |
|--------|-----------|
| Communication | O(n) |
| Server compute | O(n) |
| Client compute | O(n) |
| Privacy | Perfect |

For Ethereum's full state (~100GB+), downloading everything is not viable. But this is our baseline. Any PIR scheme we build must achieve better communication cost while preserving privacy.

## Definitions

Before moving on, nail these terms:

- **Database `D`**: array of `n` elements, each of size `b` bits
- **Query**: what the client sends to the server(s)
- **Answer**: what the server(s) return
- **Privacy**: the server's view of the query reveals nothing about `i`
- **Correctness**: the client can always recover `D[i]` from the answers

## What We're Optimizing For

The central question of PIR: **can we do better than O(n) communication?**

The answer, as we'll see, depends on our assumptions:
- With one server and no computational assumptions: **no** (Chor et al. proved this)
- With two non-colluding servers: **yes** (chapter 02)
- With one server and computational assumptions (LWE): **yes** (chapter 03)

## Run It

```bash
python naive_pir.py
```

The script shows the cost scaling as database size grows, making it concrete why O(n) is unacceptable.

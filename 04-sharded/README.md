# Chapter 04 — Sharded PIR

## The Problem with a Monolithic Database

Applying PIR to all of Ethereum state as a single database is impractical:

- Different data has different **update frequencies** (recent blocks change constantly; historical data is frozen)
- Different data has different **size characteristics** (a few hundred MB for recent state, 100GB+ for full history)
- No single PIR scheme is optimal for all these profiles

## The Sharding Insight

Split the database into slices. Use the optimal PIR scheme for each slice's characteristics. Then: **send genuine queries to all slices simultaneously** — but only one query is real.

```
Client
  |
  |── genuine query → [Express slice]   (you want something recent)
  |── decoy  query  → [Fresh slice]     (random, server can't tell)
  |── decoy  query  → [Medium slice]    (random, server can't tell)
  └── decoy  query  → [Archival slice]  (random, server can't tell)
```

The server sees k queries — one per slice. It cannot distinguish the genuine query from the decoys. **Privacy is equivalent to a monolithic system**, because an adversary observing which slice received a genuine query learns nothing (all slices always receive a query).

## The Ethereum Slices (from Ali Atiia & Keewoo Lee's proposal)

| Slice | Content | Size | Update Frequency | Best PIR Scheme |
|-------|---------|------|-----------------|----------------|
| Express | Latest 128 blocks, hot accounts | ~few hundred MB | Every block (~12s) | Client-stateless (YPIR/InsPIRe) |
| Fresh | Active account state, recent storage | GB range | Frequent | SimplePIR with sidecar |
| Medium | Less active accounts, older storage | ~10s GB | Moderate | SimplePIR |
| Large | Historical account snapshots | ~100s GB | Low | DoublePIR / SimplePIR |
| Huge | Full state history | ~TB | Append-only | SimplePIR + sidecar |
| Archival | Complete historical snapshots | ~multi-TB | Append-only | SimplePIR (hint cached) |

## The Sidecar Pattern (for mutable slices)

When a slice's database updates, any client-stateful PIR scheme (those requiring hints) becomes stale. The sidecar pattern handles this:

```
Main engine:  bulk of data at snapshot S₀  (stable, expensive hint generated once)
Sidecar:      entries changed since S₀     (small, cheap re-query)

Client queries both. Sidecar answer overrides main answer if entry was updated.
Periodically: fold sidecar into main, regenerate hint.
```

## Timing Side-Channel

Different slice sizes mean different response latencies. A passive network observer watching response times could infer which slice got the genuine query.

Mitigations:
1. **Network-level privacy**: route through Tor or a mixnet
2. **Padding**: all responses padded to the same length
3. **Constant-time responses**: server always responds in fixed time regardless of slice

## Run It

```bash
python sharded_pir.py
```

This demo simulates the full pipeline: 6 Ethereum-like slices, genuine query to one, decoy queries to the rest, client recovers the target value.

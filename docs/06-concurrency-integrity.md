# 06 — Concurrency Integrity: Locks, Atomic Claims, Crash Safety

> Sources: `persist_inbox_sync` / dispatcher in the private repo (patterns
> shown below), `core/lock_service.py`.

Multi-worker async systems die by races: duplicate notifications, lost
updates, phantom claims after crashes. NitrClaw's rule of thumb:
**every shared-state transition is a single atomic SQL statement**, and
**nothing holds a DB session across network I/O**.

## 1. Postgres advisory locks for read-modify-write

Inbox persistence serializes per user with a transaction-scoped advisory lock:

```sql
SELECT pg_advisory_xact_lock(hashtext(:key));   -- key = "inbox:user:{id}"
```

* Blocks until any competing transaction for this user commits; auto-released
  at commit/rollback — **no lock can leak on exceptions**.
* Inside the lock, current DB state is re-read (the pre-network snapshot may
  be stale), preventing spurious unique-constraint crashes from racing syncs.

## 2. Atomic claim queries (`FOR UPDATE SKIP LOCKED`)

Event dispatch and scheduler claims use the canonical pattern:

```sql
UPDATE events SET claimed_at = NOW(), claimed_by = :worker
WHERE id IN (SELECT id FROM events
             WHERE sent = FALSE AND permanent_failure = FALSE
               AND (claimed_at IS NULL OR claimed_at < NOW() - interval)
             ORDER BY id LIMIT :batch
             FOR UPDATE SKIP LOCKED)
RETURNING *
```

Two workers can never claim the same event; stale claims are reclaimed by a
background reaper so a crashed worker's work is never lost.

## 3. Crash windows measured in milliseconds

The old design sent N notifications then bulk-marked them sent (~30s crash
window ⇒ up to N duplicates on restart). Now every event is marked sent
**immediately** after its individual send succeeds — worst case is exactly
one duplicate for the event whose send just returned.

## 4. Retry budgets only burn on real attempts

Claim/reclaim/restart cycles never touch `attempt_count`; it increments only
when a delivery attempt genuinely failed. Restarts can therefore never
silently drop unsent notifications by exhausting someone's retry budget.

## 5. Lease hygiene

DB-recovery waits happen **before** taking a pooled portal session or gateway
slot — during a database outage no authenticated NITRIS session sits pinned
for minutes waiting on `SELECT 1`.

## 6. First-population invariant (implicit baseline)

A user's first-ever inbox population — whichever racing sync performs it — is
structurally silent (no notification events). Historical backlog can never
burst as "new message" alerts regardless of which code path wins a race.

## 7. Orphans are terminal, not silent

Events whose user was deleted are marked `permanent_failure` with an explicit
error string — nothing vanishes without a trace.

# 03 — NITRIS Gateway: The Single Chokepoint

> Source: `core/gateway.py` (verbatim copy).

Every outbound request to the college portal passes through exactly one
object: `NitrisGateway`. There is no side door — handlers, job workers,
session pool and registration all acquire the same gate. This is what keeps
NitrClaw from getting the campus IP banned.

## Layers inside the gate

### 1. Adaptive admission controller
* A concurrency **ceiling** (default 8) enforced by an `asyncio.Condition`
  sized to the *current* effective cap — unlike a fixed semaphore, downward
  adaptation genuinely throttles.
* **Downward-only adaptation:** on failures the effective limit shrinks and
  login pacing widens; recovery raises it back only via measured successes.
* **Reserved interactive slots** (default 2): background sync storms can never
  consume the last slots — a student tapping their dashboard always gets in.

### 2. Login pacing + burst bucket
* Logins are the expensive legacy-ASP.NET operation and the most ban-prone.
* Strict minimum interval between sequential logins (default 1.5s ⇒ ~40
  logins/min ceiling) plus a token-bucket burst (default 3).
* Deterministic grant queue: earliest **interactive** waiter is served before
  background waiters.

### 3. Circuit breaker (`CLOSED → OPEN → HALF_OPEN`)
* `consecutive_errors ≥ threshold` (default 10) ⇒ OPEN: all portal traffic is
  rejected fast for a recovery window instead of hammering a sick portal.
* HALF_OPEN admits **exactly one** probe (`_probe_in_flight` guard) — a
  stampede of probes cannot re-trip the breaker into a flap.
* While OPEN, schedulers skip claiming new work and registrations fail with a
  friendly "portal is being hit hard, retry in ~60s" message.

### 4. Quarantine backstop
`login_through_gateway(..., user_id=...)` refuses quarantined users in O(1)
from the in-memory guard — defense-in-depth behind the DB flag (see doc 02).

## Why one chokepoint matters

| Without gateway | With gateway |
|---|---|
| N parallel features × M retries = unbounded portal load | One queue, one ceiling, adaptive under failure |
| Any bug can ban the campus IP for everyone | Circuit breaker sacrifices availability to guarantee the IP survives |
| Background jobs starve interactive users | Reserved slots guarantee tap latency |

## Observability

`GatewayMetrics` (requests, logins, errors, circuit trips/state, last error)
is exposed through the admin `/status` command — capacity incidents are seen,
not guessed.

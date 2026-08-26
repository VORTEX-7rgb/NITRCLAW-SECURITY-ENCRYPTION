# 05 — Abuse Controls: Rate Limiting & Single-Flight

> Source: `core/rate_limiter.py`, `core/lock_service.py` (verbatim copies),
> `app/config.py` cooldown table, job-queue dedup keys.

Rate limiting in NitrClaw protects **three** parties at once: the student
(from their own spammy taps), the portal (from load that looks like an
attack), and the campus IP (from ban risk).

## Per-user operation cooldowns (`OperationCooldown`)

Every expensive user action has a per-user cooldown window (seconds,
env-tunable — see `env/.env.example`):

| Operation | Default window |
|---|---|
| Attendance refresh | 60s |
| Inbox refresh | 60s |
| Timetable manual sync | **4h** (timetables change ~never mid-semester) |
| Attachment download | 10s |
| Papers search | 10s |

Design details:

* Keys are `{user_id}:{operation}[:{object}]` — per-object granularity where
  it matters (e.g. downloading two different attachments is independent).
* **Bounded memory:** expired keys are pruned every N successful writes
  (amortized O(1)); the map can never grow without bound under a scrape.
* All checks/set/clear happen under one `asyncio.Lock` — no TOCTOU double-set.

## Release-on-failure pattern

A cooldown is set *before* enqueueing a job — but if the queue rejects the
job (depth cap), the cooldown is explicitly cleared. A rejected request must
never leave the user locked out with nothing scheduled.

## Single-flight deduplication

Duplicate concurrent operations are collapsed at the job-queue layer via
dedup keys:

* `timetable_sync:{user_id}` — tapping ⚡ twice enqueues ONE job.
* `onboarding:user:{user_id}` — the post-registration baseline sync runs once.
* `inbox_refresh:user:{user_id}` — refresh spam merges into one sync.

## User-level mutual exclusion

`user_lock` (in-memory set + lock) prevents the same student from running two
heavy sync flows simultaneously.

## Registration admission control

Registrations are capped by a semaphore with a bounded wait (30s): during a
launch-week stampede, latecomers get a polite "retry shortly" instead of a
thundering herd of paced logins against the portal.

## Notification anti-spam (dispatcher)

* Per-user message-event digesting: a burst of notice events reaches the
  student as ONE numbered bubble, not N pings.
* Global pacing ≈28 msg/s stays strictly under Telegram's broadcast ceiling,
  with FloodWait-aware retry.

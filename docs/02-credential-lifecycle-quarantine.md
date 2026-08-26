# 02 — Credential Lifecycle & Quarantine Gate

> Source: `core/auth_gate.py` (verbatim copy), registration handlers,
> `core/gateway.py` (in-memory guard).

## Lifecycle overview

```
 register ──▶ VALID ──▶ confirmed LoginError ──▶ QUARANTINED ──▶ /forgot re-register ──▶ VALID
                ▲                                                            │
                └────────────── on_credentials_updated() ◄──────────────────┘
```

## 1. Intake (registration)

* Password arrives as a Telegram message → **deleted from chat immediately**
  (see `patterns/password-message-selfdestruct.py`) → verified against the
  portal through the gateway's explicit `verify_credentials()` path →
  Fernet-encrypted → persisted.
* Verification during registration is the **only** login path that may bypass
  quarantine checks — it is explicit and user-initiated by definition.

## 2. The hard invariant

> **One confirmed `LoginError` for user X ⇒ X is quarantined until X
> explicitly re-registers. No automatic login attempt may occur for X.**

Two independent enforcement layers:

1. **DB source of truth** — `users.credentials_valid = FALSE`.
2. **Gateway in-memory guard** — `nitris_gateway._quarantined` set lets
   `login_through_gateway(...)` refuse a quarantined user in O(1), *without
   touching the DB inside the gateway lock*. Seeded at every boot via
   `init_quarantine()` so restarts never forget.

Every automatic login path must call `load_user_credentials()` (raises
`CredentialsQuarantinedError`) *and* go through the gateway — bypassing both
requires writing new code, not misusing existing code.

## 3. Why "confirmed" matters (the H1 principle)

Only `LoginError` — the portal responded and rejected the credentials — may
trigger `on_login_failure()`. `LoginUnavailableError` (portal down, 5xx,
timeout, circuit open) must **never** quarantine anyone:

> An outage is not proof of bad credentials.

Without this rule, one NITRIS outage would mass-quarantine the entire student
body and lock everyone out of auto-syncs.

## 4. Atomic first-failure flip + notification dedupe

```sql
UPDATE users
SET credentials_valid = FALSE, ...
WHERE id = :user_id AND credentials_valid = TRUE
RETURNING telegram_id
```

* The `AND credentials_valid = TRUE` predicate makes the flip **idempotent**:
  concurrent failures (inbox + attendance racing) produce exactly **one**
  quarantine notification — the loser's UPDATE returns zero rows.
* Notification is fire-and-forget *outside* any transaction/lock, so a slow
  Telegram send can never hold DB or gateway resources hostage.

## 5. Recovery

`on_credentials_updated(user_id)` after a successful explicit re-registration:

* flips `credentials_valid` back to TRUE,
* bumps `credentials_version` (one fresh attempt per credential version),
* resets failure counters/cooldowns,
* clears the gateway in-memory guard,
* re-arms any auto-sync schedule that hit terminal `'disabled'` state — so a
  student who fixes their password gets their attendance/inbox sync back
  without admin intervention.

## Threats this design answers

| Threat | Answer |
|---|---|
| Stolen password guess-loop against NITRIS | One rejection ⇒ permanent stop; no retry storm that could ban the campus IP |
| Wrongful lockdown during outage | H1 principle: only confirmed rejections quarantine |
| Restart amnesia | Guard re-seeded from DB at boot |
| Duplicate spam on concurrent failures | Atomic conditional UPDATE with RETURNING rowcount dedupe |

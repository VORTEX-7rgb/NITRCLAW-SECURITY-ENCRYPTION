# 04 — Session Hygiene: Pooled Authenticated Clients

> Source: `core/session_pool.py` (verbatim copy).

After login, the portal session lives in httpx cookies + ASP.NET session
state. NitrClaw pools these authenticated `NitrisClient` objects per user so
background syncs stop paying fresh paced logins — without weakening any
security property.

## Safety model

1. **Per-user `asyncio.Lock`** serializes concurrent jobs on the same account:
   two jobs can never interleave requests on one cookie jar / ASP.NET session.
2. **Nothing bypasses the gate**: every pooled run executes inside one
   `gateway.acquire()` slot — identical admission, circuit-breaker and pacing
   behavior as direct calls.
3. **JIT decryption (M9 invariant)**: the encrypted password is decrypted
   *inside* the held slot, handed only to the caller's work callable, and
   never logged, cached in plaintext, or stored anywhere.
4. **Automatic invalidation**: `LoginError` / `SessionExpiredError` /
   `CredentialsQuarantinedError` ⇒ entry dropped + client closed ⇒ next run
   re-authenticates fresh. Quarantine semantics are untouched because
   `login_through_gateway` remains the ONLY login path.
5. **Sliding TTL** (30 min, inside ASP.NET's typical 20–30 min server window)
   with a hard pool-size cap and lazy eviction of idle entries — the pool is
   bounded memory by construction.

## Plaintext exposure surface

| Moment | Where the password exists in plaintext |
|---|---|
| Student types it | Their own Telegram message (deleted immediately after read) |
| Registration verification | In-memory only, function scope |
| Pooled session run | In-memory only, inside the held slot |
| Everywhere else | Fernet ciphertext |

There is no code path that writes plaintext credentials to disk, logs, or the
database.

# 07 — Privacy & PII Protection

> Sources: `patterns/debug-pii-boot-guard.py`, `patterns/password-message-selfdestruct.py`,
> retention configuration in `env/.env.example`, `.gitignore`.

## What NitrClaw knows about a student

* NITRIS roll number + **encrypted** password
* Attendance snapshots, timetable, inbox notices (their own data, mirrored)
* Their Telegram chat id (delivery address)

## Controls

### 1. Password self-destruct
The plaintext password message is deleted from Telegram history immediately
after being read — the shortest possible exposure window (see `patterns/`).

### 2. DEBUG boot guard
DEBUG mode dumps full portal HTML (names, grades, notices) to disk. The bot
**refuses to start** with `DEBUG=true` unless `ALLOW_DEBUG_IN_PROD=1` is set —
a deliberate two-key action, impossible to trigger by deploy accident.

### 3. Git hygiene — PII can never enter version control
`.gitignore` blocks: `.env` (+ all variants), `debug_html/` (PII dumps),
`memory/` (internal notes), `*.log`, `*RECON*.json` (portal recon artifacts).
Only `.env.example` with placeholders is tracked.

### 4. Data minimization by retention
A background sweeper bounds how long derived data lives:

| Setting | Default | Meaning |
|---|---|---|
| `RETENTION_SNAPSHOT_KEEP` | 10 newest per module | Old attendance snapshots purged |
| `RETENTION_EVENT_DAYS` | 14 days | Terminal notification events purged |
| `RETENTION_DELETE_BATCH` / pause | 5000 rows / 0.5s | Short transactions; no long locks |

Deregistration deletes the user row and cascades their records — a student
can leave with their data purged.

### 5. No plaintext credential egress
Admin tooling can see sync health, queue depths and circuit state — never
credentials. There is no admin command that reveals any user's password.

### 6. Logs carry no secrets
Passwords are never serialized to logs (M9 JIT invariant); error strings that
reach users are static templates or HTML-escaped portal messages.

## Threat mapping

| Threat | Mitigation |
|---|---|
| DB dump leaks credentials | Fernet-at-rest; ciphertext useless without VM-side key |
| Chat forensics on student device | Password bubble self-deletes |
| Repo leak exposes ops secrets | `.env` gitignored; example file placeholders only |
| Accidental DEBUG deploy writes PII | Boot refuses without explicit override |
| Unbounded PII growth in DB | Retention sweeper bounds snapshots/events |

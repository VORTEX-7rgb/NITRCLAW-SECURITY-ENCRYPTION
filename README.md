# NITRCLAW — Security & Encryption Subsystem

Full documentation of how **NitrClaw** (a Telegram bot that mirrors NITRIS —
the NIT Rourkela student portal — for attendance, timetable, inbox and
question papers) protects student credentials, personal data, and the campus
portal itself.

> **What this repo is:** a public, secret-free reference of the security
> architecture. `core/` holds byte-exact copies of the production security
> modules; `docs/` explains every layer; `patterns/` shows the exact code
> behind each critical property. The private `collegeclaw` repository remains
> the single source of truth.

---

## The system in one picture

```
                       ┌────────────────────────────────────────────┐
 Telegram students ───▶│  aiogram handlers                          │
                       │  · password message self-destructs          │
                       │  · per-user cooldowns (rate_limiter)        │
                       └───────────────┬────────────────────────────┘
                                       │  jobs (dedup keys, priorities)
                       ┌───────────────▼────────────────────────────┐
                       │  NitrisJobQueue + durable scheduler         │
                       │  · atomic claims (FOR UPDATE SKIP LOCKED)   │
                       └───────────────┬────────────────────────────┘
                                       │
                       ┌───────────────▼────────────────────────────┐
                       │  SESSION POOL  (per-user authed clients)    │
                       │  · JIT decrypt inside held slot             │
                       │  · per-user locks, auto-invalidation        │
                       └───────────────┬────────────────────────────┘
                                       │ every request, no exceptions
                       ┌───────────────▼────────────────────────────┐
                       │  NITRIS GATEWAY                             │
                       │  · adaptive concurrency ceiling             │
                       │  · login pacing + burst bucket              │
                       │  · circuit breaker (OPEN/HALF_OPEN probe)   │
                       │  · O(1) quarantine backstop                 │
                       └───────────────┬────────────────────────────┘
                                       ▼
                            NITRIS portal (eapplication.nitrkl.ac.in)

   Persistence: Postgres ── passwords ONLY as Fernet ciphertext
                advisory locks · atomic claims · retention sweeper
   Notifications: EventDispatcher · per-user digests · ms-level crash windows
```

## The eight layers

| # | Layer | Doc | Core module |
|---|---|---|---|
| 1 | **Encryption at rest** — Fernet (AES-128-CBC + HMAC-SHA256), key validated at boot, loud-fail rotation | [01](docs/01-encryption-at-rest.md) | `core/crypto.py` |
| 2 | **Credential lifecycle & quarantine** — one confirmed bad login ⇒ locked out until explicit re-register; outage never quarantines | [02](docs/02-credential-lifecycle-quarantine.md) | `core/auth_gate.py` |
| 3 | **Portal gateway** — single chokepoint, adaptive limits, circuit breaker, ban prevention | [03](docs/03-nitris-gateway.md) | `core/gateway.py` |
| 4 | **Session hygiene** — pooled authed clients, JIT decryption, zero plaintext persistence | [04](docs/04-session-hygiene.md) | `core/session_pool.py` |
| 5 | **Abuse controls** — per-user cooldowns, bounded memory, single-flight dedup, registration admission control | [05](docs/05-abuse-controls.md) | `core/rate_limiter.py` |
| 6 | **Concurrency integrity** — advisory locks, atomic claims, ms crash windows, first-population invariant | [06](docs/06-concurrency-integrity.md) | `core/lock_service.py` |
| 7 | **Privacy & PII** — password self-destruct, DEBUG boot guard, git hygiene, retention bounds | [07](docs/07-privacy-pii.md) | `patterns/` |
| 8 | **Deployment hardening** — checklist, rotation drill, incident playbook | [08](docs/08-deployment-hardening-checklist.md) | — |

## Threat model

| Asset | Adversary / event | Defense |
|---|---|---|
| NITRIS passwords | DB dump, log scrape, chat forensics | Fernet at rest · JIT decrypt · self-destruct bubble · no-secret logs |
| Student PII | Repo leak, DEBUG deploy, unbounded growth | `.gitignore` walls · two-key DEBUG guard · retention sweeper · dereg purge |
| Campus portal access | Runaway loops, launch stampedes, portal outages | Gateway chokepoint · circuit breaker · admission control · H1 no-quarantine-on-outage |
| Notification integrity | Crashed workers, racing syncs | Atomic claims · immediate mark-sent · implicit baseline · per-user digests |
| Bot account abuse | Spam taps, concurrent flows | Cooldowns with release-on-failure · dedup keys · user locks |

## Repository layout

```
NITRCLAW-SECURITY/
├── README.md                 ← you are here
├── docs/                     ← the eight deep-dive documents
├── core/                     ← byte-exact copies of production security modules
│   ├── PROVENANCE.md         ← SHA256 manifest — verify copies against upstream
│   ├── crypto.py               encryption at rest
│   ├── auth_gate.py            credential quarantine gate
│   ├── gateway.py              portal chokepoint / circuit breaker
│   ├── session_pool.py         pooled authenticated clients (JIT decrypt)
│   ├── rate_limiter.py         per-user operation cooldowns
│   └── lock_service.py         user-level mutual exclusion
├── patterns/                 ← verbatim excerpts proving key properties
│   ├── password-message-selfdestruct.py
│   └── debug-pii-boot-guard.py
└── env/
    └── .env.example          ← sanitized configuration template (placeholders only)
```

## Verify integrity

```bash
sha256sum -c <(grep -oP '`\K[0-9A-F]{64}(?=`)' core/PROVENANCE.md | paste -d' ' - <(ls core/*.py))
# or manually compare with Get-FileHash on Windows — see core/PROVENANCE.md
```

## Publishing this folder to GitHub

This folder is designed to be dropped into
[`VORTEX-7rgb/NITRCLAW-SECURITY-ENCRYPTION`](https://github.com/VORTEX-7rgb/NITRCLAW-SECURITY-ENCRYPTION)
as the repository root:

```bash
cd NITRCLAW-SECURITY
git init
git add .
git commit -m "NitrClaw security & encryption subsystem documentation"
git branch -M main
git remote add origin https://github.com/VORTEX-7rgb/NITRCLAW-SECURITY-ENCRYPTION.git
git push -u origin main
```

The bundled `.gitignore` keeps it safe forever after: real `.env` files,
PII dumps (`debug_html/`, `memory/`, logs) can never be committed by accident.

## Status

* Snapshot date: **2026-08-25**
* All incident regression guards live in the private repo's test suite
  (`pytest`) — every documented behavior here is pinned by a test there.

# Provenance & Integrity

Every file in `core/` is a **byte-exact copy** of a security module from the
private `collegeclaw` (NitrClaw) production repository, snapshotted 2026-08-25.
The `patterns/` files are clearly-marked verbatim excerpts.

The live source of truth is always the private repository — these copies exist
so the security architecture can be reviewed publicly without exposing any
operational secret.

## Verify a copy matches upstream

```bash
sha256sum core/crypto.py   # compare against the table below
```

(PowerShell: `Get-FileHash -Algorithm SHA256 core\crypto.py`)

| File | Upstream path | SHA256 |
|---|---|---|
| core/crypto.py | app/db/crypto.py | `B301D0307745D004735BE73D18F936F91E169F9C6AAA21659BD92327DE55E63B` |
| core/auth_gate.py | app/nitris/auth_gate.py | `41380C83EFEB2074E61918BAC942856AA9D222A44F3FDA794B69AAF6FA764C9D` |
| core/gateway.py | app/nitris/gateway.py | `8DCC6E042AAD61256DA6A57A390EE9B345D6DE2D6EB9BC709E69DF67FBC42B47` |
| core/rate_limiter.py | app/nitris/rate_limiter.py | `B778011F7DC6B757765E4C7F657E6EBB3F5CB120C6613E99D35E32C8BC0DF17C` |
| core/lock_service.py | app/services/lock_service.py | `BC463D2C11CAC7AB71B42F9C34F2E99D5134AA9FB18F8FF31BFC430C5608E73B` |
| core/session_pool.py | app/nitris/session_pool.py | `7B9170CEB36EBE97B9BE5BBD3272B88A1B04C2F2B1981825C21C3B436A2AF123` |

> Note: the upstream files import `app.config`, so these copies are not
> runnable standalone — they are reference implementations for security review.

## Secret hygiene of this snapshot

Before publishing, the snapshot was scanned for:
- live bot tokens / API keys,
- Fernet keys,
- database credentials,
- admin Telegram IDs,
- student PII (roll numbers, names, snapshots).

Result: **clean**. `env/.env.example` contains placeholders only. No `.env`,
no `debug_html/`, no `memory/` notes, and no test fixtures were copied.

# 01 — Encryption At Rest

> Source: `core/crypto.py` (verbatim copy), `app/db/models.py` (schema),
> `app/config.py` (key management).

## What is encrypted

| Data | Protection |
|---|---|
| NITRIS portal passwords | **Fernet symmetric encryption**, column `users.encrypted_password` |
| Everything else (attendance snapshots, inbox bodies, timetable) | Stored as scraped from the portal the student already has access to; never contains credentials |

The NITRIS password is the crown jewel — with it, an attacker could log into
the student's official college account. It is therefore:

1. **Never stored in plaintext** — encrypted before the first DB write.
2. **Never logged** — no code path serializes it (M9 invariant: decrypt
   just-in-time inside a held session slot, pass only to the work callable).
3. **Never sent back to the user** — not even to admins.

## The cipher: Fernet (`cryptography` package)

Fernet is a modern authenticated-symmetic construction:

```
token = base64url( version ‖ timestamp ‖ IV ‖ AES-128-CBC(ciphertext) ‖ HMAC-SHA256 )
```

* **Confidentiality:** AES-128-CBC with a random 128-bit IV per token.
* **Integrity:** HMAC-SHA256 over the full token — tampering/ciphertext
  substitution fails closed.
* **Replay metadata:** embedded timestamp enables TTL checks at the
  application layer if ever needed.

A Fernet key is exactly **32 bytes** = 16-byte HMAC signing key + 16-byte AES
encryption key, encoded URL-safe base64:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## Key management

* The key lives **only** in the `ENCRYPTION_KEY` environment variable on the
  production VM. It is gitignored (`.env` never enters version control).
* `crypto.py` validates the key **at import time** — wrong length/format or a
  missing key crashes startup loudly instead of silently writing garbage.
* Rotation is supported natively: `rotate_encryption_keys(users, old_key,
  new_key)` decrypts each credential with the old key and re-encrypts with the
  new one, failing loudly (raise, not skip) if any single record cannot be
  decrypted — so an aborted rotation can never leave half-migrated rows
  unnoticed.

## Failure semantics (fail loud, not silent)

```python
if not config.ENCRYPTION_KEY:
    raise ValueError("ENCRYPTION_KEY environment variable is missing...")
validate_key(config.ENCRYPTION_KEY)
```

There is deliberately **no** fallback to a hardcoded key, no obfuscated
default, no "encrypt with empty key" path. If the key is wrong, the bot does
not run.

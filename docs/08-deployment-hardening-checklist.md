# 08 — Deployment Hardening Checklist

Run top-to-bottom on every fresh VM. Every unchecked box is an incident
waiting for a date.

## 1. Secrets

- [ ] Generate a Fernet key:  
      `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
- [ ] `.env` created from `env/.env.example`; `BOT_TOKEN`, `ENCRYPTION_KEY`,
      `DATABASE_URL`, `ADMIN_TELEGRAM_IDS` filled with real values.
- [ ] `DATABASE_URL` uses a **non-default** Postgres password.
- [ ] `chmod 600 .env` — the file is root/app-owner readable only.
- [ ] Confirm `.env` is NOT in any backup that leaves the VM unencrypted.

## 2. Repo hygiene

- [ ] `git ls-files | grep -i "\.env$"` returns nothing but `.env.example`.
- [ ] `rg "BOT_TOKEN=8|ENCRYPTION_KEY=[A-Za-z0-9_-]{40,}" .` over the repo
      returns nothing real.
- [ ] `DEBUG=false` in production `.env` (boot guard enforces, don't test it).

## 3. Database

- [ ] Postgres listens on localhost/VPC only — never 0.0.0.0 public.
- [ ] App role has privileges only on its own schema/database.
- [ ] Nightly `pg_dump`, encrypted at rest.

## 4. Process & network

- [ ] Bot runs as a non-root systemd unit (`Restart=always`).
- [ ] VM firewall: inbound SSH (key-only) only; everything else outbound.
- [ ] Automatic security updates enabled.

## 5. Key rotation drill

- [ ] Practice the rotation path annually: decrypt-all with old key →
      re-encrypt with new key (`rotate_encryption_keys`) → swap `ENCRYPTION_KEY`
      → restart. Rotation fails loudly on the first bad record — never
      half-applies silently.

## 6. Incident playbook

| Symptom | Action |
|---|---|
| Suspected key/token leak | Rotate bot token via @BotFather + Fernet rotation drill; audit DB access logs |
| Portal bans campus IP | Verify circuit breaker OPEN in `/status`; stop workers; coordinate before resuming |
| Mass quarantine after outage | Check `/status` metrics: `LoginUnavailableError` must NEVER quarantine (H1). Re-register affected users if a confirmed rejection did slip through |
| Duplicate notifications after crash | Expected max: one duplicate for the in-flight event; more ⇒ file bug against dispatcher claim logic |

## 7. Upgrades

- [ ] Read the changelog for security-relevant notes before deploying.
- [ ] Run the full test suite (`pytest`) — it contains regression guards for
      every past security incident (quarantine dedupe, edit-payload crashes,
      baseline spam race, dispatcher retry budgets).

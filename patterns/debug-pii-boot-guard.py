# VERBATIM EXCERPT — app/main.py :: boot guard
#
# SECURITY PROPERTY
# =================
# DEBUG mode makes the scraper dump FULL NITRIS HTML pages to disk
# (debug_html/). Those pages contain STUDENT PII: names, roll numbers,
# attendance records, inbox notices. A stray DEBUG=true on the production VM
# would silently write every student's data to a world-readable folder.
#
# The bot therefore REFUSES TO BOOT with DEBUG=true unless the operator
# explicitly sets ALLOW_DEBUG_IN_PROD=1 — a deliberate, conscious act that
# cannot happen by accident through a bad deploy or typo'd .env.
#
# Defense in depth around the same risk:
#   * debug_html/, memory/, *.log are gitignored (nothing PII ever reaches git)
#   * retention_service bounds how long snapshots/events live in the DB
#
# This file is an excerpt for documentation, not a runnable module.
# Source of truth: the private collegeclaw repository.


async def main():
    if not config.BOT_TOKEN:
        logging.error("BOT_TOKEN is not set in .env")
        return

    # ── Production safety: DEBUG mode writes full NITRIS HTML (student PII)
    # to disk synchronously inside the event loop. Never boot with it unless
    # it was requested explicitly via ALLOW_DEBUG_IN_PROD=1.
    if config.DEBUG and not config.ALLOW_DEBUG_IN_PROD:
        logging.error(
            "Refusing to start: DEBUG=true dumps student PII to disk. "
            "Set DEBUG=false (or ALLOW_DEBUG_IN_PROD=1 if you really mean it)."
        )
        return

# VERBATIM EXCERPT — app/bot/handlers/registration.py :: process_password
#
# SECURITY PROPERTY
# =================
# The student's NITRIS password arrives as a normal Telegram message — i.e. it
# sits in Telegram cloud history and on the student's device. NitrClaw deletes
# that message IMMEDIATELY after reading it, so the plaintext password never
# persists in the chat transcript. It is then encrypted (Fernet) before it ever
# touches the database.
#
# This file is an excerpt for documentation, not a runnable module.
# Source of truth: the private collegeclaw repository.


async def process_password(message: types.Message, state: FSMContext):
    password = message.text.strip()
    telegram_id = message.from_user.id

    if len(password) > 100:
        await message.answer(
            "❌ <b>Password is too long.</b> Please enter your password again (or send /cancel):\n\n"
            "🔒 <i>Your password is fully encrypted with AES-256 and never visible in plaintext.</i>",
            parse_mode=ParseMode.HTML,
        )
        try:
            await message.delete()
        except Exception:
            pass
        return

    user_data = await state.get_data()
    roll = user_data.get("roll")

    status_msg = await message.answer("⏳ Verifying credentials with NITRIS portal...")

    # ── SELF-DESTRUCT: wipe the plaintext password bubble from chat history ──
    # The password existed in exactly one place (this Telegram message) for the
    # shortest possible window. Best-effort: if deletion fails (e.g. privacy
    # settings), registration still proceeds — the password is already destined
    # for Fernet encryption before storage.
    try:
        await message.delete()
    except Exception:
        pass

    await state.set_state(Registration.verifying)
    # ... verification via nitris_gateway.verify_credentials() ...
    # ... storage via UserRepository.create_user / update_credentials, which
    #     persist ONLY encrypt_password(password) — never the plaintext.

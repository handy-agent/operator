# What it does: Registers the business phone number (BUSINESS_PHONE) with Thumbtack's Business Phone Numbers
#   API for the connected business (THUMBTACK_BUSINESS_ID), named BUSINESS_NAME. Needed for Thumbtack
#   Numbers (lead calls/texts, caller ID). Checks what's registered first: creates the number if missing
#   (or deleted), updates its name if it differs, otherwise leaves it as is.
#   Docs: https://developers.thumbtack.com/docs/pro-integrations/phone-numbers
# When it runs: On app startup (register_on_startup) — logs success or failure, never stops the app.
# What calls it: app/main.py (lifespan); tests/test_business_phone.py.
import logging
import os
import re

from . import business

log = logging.getLogger("operator")


def normalize(raw: str) -> str:
    """US number in E.164: '8308904061' / '(830) 890-4061' / '+1 830 890 4061' -> '+18308904061'."""
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) != 10:
        raise ValueError(f"Not a 10-digit US phone number: {raw!r}")
    return f"+1{digits}"


def _env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"{name} missing in env (see .env.example)")
    return value


async def register(client) -> str:
    """Checks the registered numbers, then creates or updates ours. Returns "created", "updated" or "unchanged"."""
    business_id = _env("THUMBTACK_BUSINESS_ID")
    phone_number = normalize(_env("BUSINESS_PHONE"))
    name = business.profile()["BUSINESS_NAME"]
    registered = await client.list_business_phones(business_id)
    existing = next(
        (item for item in registered if item.get("phoneNumber") == phone_number and not item.get("isDeleted")),
        None,
    )
    if existing is None:
        await client.create_business_phone(business_id, phone_number, name)
        return "created"
    if existing.get("name") != name:
        await client.update_business_phone(business_id, existing["phoneNumberID"], phone_number, name)
        return "updated"
    return "unchanged"


async def register_on_startup(make_client) -> None:
    """register(), logged. A failure (including a client that can't be built, e.g. missing API env) is
    logged, not raised, so the app still starts."""
    try:
        result = await register(make_client())
    except Exception:
        log.exception("Business phone registration failed")
        return
    # warning, not info: nothing configures logging, so only warning and above reach the output (same as notes).
    log.warning("Business phone %s %s", normalize(os.environ["BUSINESS_PHONE"]), result)

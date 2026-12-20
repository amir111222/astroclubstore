import json
import logging
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from django.conf import settings

from .phone import local_phone

logger = logging.getLogger(__name__)


class SMSProviderError(Exception):
    """A safe-to-display SMS provider failure; never contains credentials or OTP values."""


# Lookup verify API: https://kavenegar.com/rest.html#sms-Lookup
_KAVENEGAR_USER_ERRORS = {
    411: "شمارهٔ همراه معتبر نیست.",
    418: "اعتبار حساب پیامک کافی نیست.",
    422: "کد تأیید قابل ارسال نیست.",
    424: "الگوی پیامک کاوه‌نگار پیدا نشد یا هنوز تأیید نشده است.",
    426: "سرویس اعتبارسنجی کاوه‌نگار برای این حساب فعال نیست.",
    428: "ارسال کد از طریق تماس ممکن نیست.",
    431: "کد تأیید قابل ارسال نیست.",
    432: "الگوی پیامک باید شامل %token باشد.",
    607: "سرویس پیامک درخواست را نپذیرفت.",
}


def _return_status(payload):
    if not isinstance(payload, dict):
        return None
    result = payload.get("return") or {}
    try:
        return int(result.get("status"))
    except (TypeError, ValueError):
        return None


def _kavenegar_lookup(receptor, token, template):
    api_key = (getattr(settings, "KAVENEGAR_API_KEY", "") or "").strip()
    base = (getattr(settings, "KAVENEGAR_API_BASE_URL", "") or "https://api.kavenegar.com/v1").rstrip("/")
    endpoint = f"{base}/{quote(api_key, safe='')}/verify/lookup.json"
    query = {
        "receptor": receptor,
        "token": token,
        "template": template,
        "type": (getattr(settings, "KAVENEGAR_OTP_TYPE", "sms") or "sms"),
    }
    request = Request(
        f"{endpoint}?{urlencode(query)}",
        headers={"Accept": "application/json"},
        method="GET",
    )
    timeout = getattr(settings, "KAVENEGAR_TIMEOUT", 8)
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            logger.warning("kavenegar http error code=%s", getattr(exc, "code", "?"))
            raise SMSProviderError("ارتباط با سرویس پیامک برقرار نشد.") from exc
    except (URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        logger.warning("kavenegar unreachable")
        raise SMSProviderError("ارتباط با سرویس پیامک برقرار نشد.") from exc
    status = _return_status(payload)
    if status != 200:
        logger.warning("kavenegar rejected status=%s", status)
        raise SMSProviderError(_KAVENEGAR_USER_ERRORS.get(status, "سرویس پیامک درخواست را نپذیرفت."))
    return True


def send_verification_code(phone_number, code):
    api_key = (getattr(settings, "KAVENEGAR_API_KEY", "") or "").strip()
    template = (getattr(settings, "KAVENEGAR_OTP_TEMPLATE", "") or "").strip()
    token = str(code).strip()
    if not api_key and settings.DEBUG and getattr(settings, "OTP_CONSOLE_FALLBACK", True):
        # Development only: print the code instead of sending an SMS.
        print(f"[DEV OTP] {local_phone(phone_number)} -> {code}", flush=True)
        return True
    if not api_key or not template:
        raise SMSProviderError("سرویس پیامک پیکربندی نشده است.")
    # Lookup token: no space/newline/underscore; max 100 chars (status 431 / 422).
    if not token or len(token) > 100 or any(ch in token for ch in (" ", "\n", "\t", "_")):
        raise SMSProviderError("کد تأیید قابل ارسال نیست.")
    return _kavenegar_lookup(local_phone(phone_number), token, template)

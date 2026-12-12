import base64
import hashlib
import hmac
import io
import json
import os
import random
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional, Tuple

try:
    import segno
except ImportError:  # pragma: no cover
    segno = None


class PeyClientError(Exception):
    pass


def sanitize_concept(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text or "")
    ascii_text = "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")
    cleaned = re.sub(r"[^a-zA-Z0-9\s:#.\-_]", " ", ascii_text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return (cleaned or "WooCommerce CoDi")[:40]


def sanitize_num_ref(num_ref: Optional[str] = None) -> str:
    digits = re.sub(r"\D", "", num_ref or "")
    if digits:
        return digits[:7]
    return str(random.randint(100000, 999999))


def render_qr_svg(qr_string: str) -> str:
    """
    Genera código QR en SVG inline sin depender de servidores externos.
    """
    if not qr_string or segno is None:
        return ""
    buf = io.BytesIO()
    qr = segno.make(qr_string, error="m")
    qr.save(buf, kind="svg", xmldecl=False, scale=1, border=2, dark="#0f172a", omitsize=True)
    return buf.getvalue().decode("utf-8")


def sign_wp_payload(raw_body: str, timestamp: str, secret: str) -> str:
    signed_content = f"{timestamp}.{raw_body}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), signed_content, hashlib.sha256).hexdigest()


def verify_wp_signature(
    raw_body: str,
    headers: Dict[str, Any],
    secret: str,
    tolerance_seconds: int = 300,
    now_ts: Optional[int] = None,
) -> bool:
    """
    Verifica firmas HMAC-SHA256 enviadas por el plugin WordPress:
    - X-Pey-Wp-Timestamp + X-Pey-Wp-Signature = HMAC_SHA256(secret, "{ts}.{raw_body}")
    """
    if not secret:
        return True

    norm = {str(k).lower(): str(v) for k, v in (headers or {}).items() if v is not None}
    got_sig = norm.get("x-pey-wp-signature", "").strip()
    got_ts = norm.get("x-pey-wp-timestamp", "").strip()

    if not got_sig or not got_ts:
        return False

    try:
        ts_int = int(got_ts)
    except ValueError:
        return False

    current = int(now_ts if now_ts is not None else time.time())
    if abs(current - ts_int) > tolerance_seconds:
        return False

    expected_sig = sign_wp_payload(raw_body, got_ts, secret)
    return hmac.compare_digest(expected_sig, got_sig)


def verify_wp_secret_header(headers: Dict[str, Any], secret: str) -> bool:
    if not secret:
        return True
    norm = {str(k).lower(): str(v) for k, v in (headers or {}).items() if v is not None}
    provided = norm.get("x-pey-wp-secret", "")
    return bool(provided) and hmac.compare_digest(provided, secret)


def _decode_whsec_secret(secret: str) -> bytes:
    raw = (secret or "").strip()
    if raw.startswith("whsec_"):
        raw = raw[len("whsec_") :]
    padding = "=" * (-len(raw) % 4)
    return base64.b64decode(raw + padding)


def verify_standard_webhook(
    raw_body: str,
    headers: Dict[str, Any],
    secret: str,
    tolerance_seconds: int = 300,
    now_ts: Optional[int] = None,
) -> Tuple[bool, str]:
    """
    Verifica firma Standard Webhooks (webhook-id, webhook-timestamp, webhook-signature)
    usando exclusivamente biblioteca estándar de Python.
    """
    norm = {str(k).lower(): str(v) for k, v in (headers or {}).items() if v is not None}
    wh_id = norm.get("webhook-id", "")
    wh_ts = norm.get("webhook-timestamp", "")
    wh_sig = norm.get("webhook-signature", "")

    if not secret:
        return False, wh_id or ""

    if not wh_id or not wh_ts or not wh_sig:
        return False, wh_id

    try:
        ts_int = int(wh_ts)
    except ValueError:
        return False, wh_id

    current = int(now_ts if now_ts is not None else time.time())
    if abs(current - ts_int) > tolerance_seconds:
        return False, wh_id

    key_bytes = _decode_whsec_secret(secret)
    signed_content = f"{wh_id}.{wh_ts}.{raw_body}".encode("utf-8")
    expected_b64 = base64.b64encode(
        hmac.new(key_bytes, signed_content, hashlib.sha256).digest()
    ).decode("ascii")

    for token in wh_sig.split():
        if "," not in token:
            continue
        version, sig_value = token.split(",", 1)
        if version == "v1" and hmac.compare_digest(expected_b64, sig_value):
            return True, wh_id

    return False, wh_id


class PeyClient:
    def __init__(
        self,
        api_key: Optional[str] = None,
        webhook_secret: Optional[str] = None,
        base_url: Optional[str] = None,
    ) -> None:
        self.api_key = (api_key if api_key is not None else os.getenv("PEY_API_KEY", "")).strip()
        self.webhook_secret = (
            webhook_secret if webhook_secret is not None else os.getenv("PEY_WEBHOOK_SECRET", "")
        ).strip()
        self.base_url = (
            base_url if base_url is not None else os.getenv("PEY_BASE_URL", "https://api.pey.mx")
        ).rstrip("/")

    @property
    def is_production(self) -> bool:
        return len(self.api_key) > 0

    def _request_json(
        self, method: str, path: str, payload: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="ignore")
            try:
                parsed = json.loads(err_body)
                msg = parsed.get("message") or parsed.get("error") or err_body
            except Exception:
                msg = err_body or f"HTTP {exc.code}"
            raise PeyClientError(str(msg)) from exc

    def create_qr_charge(
        self,
        amount: float,
        concept: str,
        expiration: int = 600,
        num_ref: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        exp = max(360, int(expiration))
        clean_concept = sanitize_concept(concept)
        clean_ref = sanitize_num_ref(num_ref)

        if not self.is_production:
            sbx_id = f"qr_sbx_{random.randint(100000, 999999)}"
            qr_string = json.dumps(
                {
                    "TYP": 20,
                    "CRY": "MXN",
                    "AMT": round(float(amount), 2),
                    "CON": clean_concept,
                    "REF": clean_ref,
                    "ID": sbx_id,
                    "MODE": "PEY-WP-SANDBOX",
                }
            )
            return {
                "mode": "sandbox",
                "id": sbx_id,
                "qrString": qr_string,
                "qrSvg": render_qr_svg(qr_string),
                "expiration": exp,
            }

        body: Dict[str, Any] = {
            "amount": round(float(amount), 2),
            "concept": clean_concept,
            "expiration": exp,
            "numRef": clean_ref,
        }
        if metadata:
            body["metadata"] = metadata

        data = self._request_json("POST", "/codi/qr", body)
        qr_string = str(data.get("qrString", ""))
        return {
            "mode": "production",
            "id": str(data.get("id", "")),
            "qrString": qr_string,
            "qrSvg": render_qr_svg(qr_string),
            "expiration": exp,
        }

    def create_push_charge(
        self,
        amount: float,
        phone_number: str,
        concept: str,
        expiration: int = 360,
        num_ref: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        digits = re.sub(r"\D", "", phone_number or "")[-10:]
        if not re.fullmatch(r"[0-9]{10}", digits):
            raise PeyClientError("Ingresa un número celular mexicano de 10 dígitos.")

        exp = max(360, int(expiration))
        clean_concept = sanitize_concept(concept)
        clean_ref = sanitize_num_ref(num_ref)

        if not self.is_production:
            tx_id = f"01SBXWP{random.randint(10000000, 99999999)}"
            return {
                "mode": "sandbox",
                "transactionId": tx_id,
                "codiId": str(int(time.time() * 1000)),
                "expiration": exp,
            }

        body: Dict[str, Any] = {
            "amount": round(float(amount), 2),
            "phoneNumber": digits,
            "concept": clean_concept,
            "expiration": exp,
            "numRef": clean_ref,
        }
        if metadata:
            body["metadata"] = metadata

        data = self._request_json("POST", "/codi/pn", body)
        return {
            "mode": "production",
            "transactionId": str(data.get("transactionId", "")),
            "codiId": str(data.get("codiId", "")),
            "expiration": exp,
        }

    def check_qr_paid(self, qr_id: str) -> bool:
        if not self.is_production or not qr_id:
            return False
        encoded = urllib.parse.quote(qr_id, safe="")
        data = self._request_json("GET", f"/transaction/codi/qr/{encoded}")
        items = (
            data
            if isinstance(data, list)
            else data.get("items") or data.get("transactions") or [data]
        )
        return any(str(item.get("status", "")).upper() == "PAID" for item in items if isinstance(item, dict))

    def check_push_paid(self, transaction_id: str) -> bool:
        if not self.is_production or not transaction_id:
            return False
        encoded = urllib.parse.quote(transaction_id, safe="")
        data = self._request_json("GET", f"/transaction/{encoded}")
        return str(data.get("status", "")).upper() == "PAID"

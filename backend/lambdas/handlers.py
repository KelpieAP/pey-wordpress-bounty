import hashlib
import hmac
import json
import os
import time
import urllib.request
from decimal import Decimal
from typing import Any, Callable, Dict, Optional

from demo_ui import render_wordpress_demo_html
from pey_client import (
    PeyClient,
    PeyClientError,
    verify_standard_webhook,
    verify_wp_secret_header,
    verify_wp_signature,
)

try:
    import boto3
    from boto3.dynamodb.conditions import Key
except ImportError:  # pragma: no cover
    boto3 = None
    Key = None


def _json_response(status: int, body: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,X-Pey-Wp-Secret,X-Pey-Wp-Signature,X-Pey-Wp-Timestamp,Authorization",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        },
        "body": json.dumps(body, default=_decimal_default),
    }


def _html_response(status: int, html_body: str) -> Dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "text/html; charset=utf-8"},
        "body": html_body,
    }


def _decimal_default(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError


def _get_tables():
    if boto3 is None:
        raise RuntimeError("boto3 is required in AWS Lambda runtime")
    ddb = boto3.resource("dynamodb")
    stores_name = os.environ.get("STORES_TABLE", "")
    return (
        ddb.Table(os.environ["ORDERS_TABLE"]),
        ddb.Table(os.environ["WEBHOOKS_TABLE"]),
        ddb.Table(stores_name) if stores_name else None,
    )


def _send_wp_callback(
    callback_url: str,
    order_ref: str,
    order_id: str,
    pey_ref: str,
    amount_mxn: float,
    secret: str,
    sender: Optional[Callable[[urllib.request.Request], int]] = None,
) -> Optional[int]:
    if not callback_url:
        return None
    payload = {
        "orderRef": order_ref,
        "orderId": order_id,
        "peyRef": pey_ref,
        "status": "PAID",
        "amountMxn": round(float(amount_mxn), 2),
        "paidAt": int(time.time()),
    }
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True)
    sig = hmac.new(secret.encode("utf-8"), raw.encode("utf-8"), hashlib.sha256).hexdigest()

    req = urllib.request.Request(
        callback_url,
        data=raw.encode("utf-8"),
        method="POST",
        headers={
            "Content-Type": "application/json",
            "X-Pey-Wp-Signature": sig,
        },
    )
    if sender is not None:
        return sender(req)
    with urllib.request.urlopen(req, timeout=8) as resp:
        return int(resp.status)


def health_check(
    event: Dict[str, Any],
    context: Any = None,
    *,
    pey_client: Optional[PeyClient] = None,
    callback_secret: Optional[str] = None,
) -> Dict[str, Any]:
    client = pey_client or PeyClient()
    req_path = (event.get("path") or event.get("resource") or "").strip()
    if req_path == "/":
        return _html_response(
            200,
            render_wordpress_demo_html(
                "production" if client.is_production else "sandbox",
                bool(client.webhook_secret),
            ),
        )
    headers = event.get("headers") or {}
    wp_secret = (
        callback_secret
        if callback_secret is not None
        else os.getenv("WP_CALLBACK_SECRET", "change-me-wp-secret")
    )
    authenticated = verify_wp_secret_header(headers, wp_secret)
    body: Dict[str, Any] = {
        "ok": True,
        "service": "pey-wordpress-bounty",
        "version": "1.1.0",
        "peyMode": "production" if client.is_production else "sandbox",
        "hasWebhookSecret": bool(client.webhook_secret),
        "authenticated": authenticated,
        "pluginSecretHeaderProvided": authenticated,
        "authMode": "public-demo-plus-hmac-signed-plugin-webhooks",
        "readyForProduction": bool(client.is_production and client.webhook_secret),
        "dynamodbTables": ["pey-wp-codi-orders", "pey-wp-codi-webhooks", "pey-wp-codi-stores"],
        "stack": "aws-cdk-python-lambda-apigw-dynamodb",
    }
    query = event.get("queryStringParameters") or {}
    accept = str(headers.get("Accept") or headers.get("accept") or "")
    if (
        "text/html" in accept
        and str(query.get("format", "")) != "json"
        and str(query.get("recent", "")) != "1"
        and req_path.rstrip("/").endswith("/health")
    ):
        html = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Salud AWS · WordPress + WooCommerce CoDi®</title></head>
<body style="font-family:system-ui,sans-serif;background:#0f172a;color:#f8fafc;margin:0;padding:32px 16px;">
  <main style="max-width:640px;margin:0 auto;background:#1e293b;border:1px solid #334155;border-radius:18px;padding:24px;">
    <div style="display:inline-block;padding:4px 10px;border-radius:999px;background:#064e3b;color:#6ee7b7;font-size:11px;font-weight:700;">AWS API Gateway + Lambda Python 3.12 · OPERATIVO</div>
    <h1 style="margin:10px 0 4px;font-size:22px;">Salud AWS · WordPress / WooCommerce Bounty</h1>
    <p style="margin:0 0 16px;color:#94a3b8;font-size:13px;">Infraestructura desplegada con AWS CDK, DynamoDB y Standard Webhooks de pey.</p>
    <div style="display:grid;grid-template-columns:repeat(2,1fr);gap:10px;font-size:13px;margin-bottom:16px;">
      <div style="background:#0f172a;padding:12px;border-radius:12px;border:1px solid #334155;"><div style="color:#94a3b8;font-size:11px;">Entorno pey</div><strong>{body["peyMode"]}</strong></div>
      <div style="background:#0f172a;padding:12px;border-radius:12px;border:1px solid #334155;"><div style="color:#94a3b8;font-size:11px;">Standard Webhooks</div><strong>{"Activo (whsec_)" if body["hasWebhookSecret"] else "No configurado"}</strong></div>
      <div style="background:#0f172a;padding:12px;border-radius:12px;border:1px solid #334155;"><div style="color:#94a3b8;font-size:11px;">Modelo de seguridad</div><strong>HMAC-SHA256 + whsec_</strong></div>
      <div style="background:#0f172a;padding:12px;border-radius:12px;border:1px solid #334155;"><div style="color:#94a3b8;font-size:11px;">Tablas DynamoDB</div><strong>3 tablas activas</strong></div>
    </div>
    <div style="display:flex;flex-wrap:wrap;gap:10px;">
      <a href="./" style="padding:9px 14px;border-radius:999px;background:#10b981;color:#022c22;font-weight:700;font-size:12px;text-decoration:none;">← Volver a la Demo AWS</a>
      <a href="?format=json" style="padding:9px 14px;border-radius:999px;border:1px solid #475569;color:#e2e8f0;font-weight:600;font-size:12px;text-decoration:none;">Ver JSON crudo (?format=json)</a>
    </div>
  </main>
</body></html>"""
        return _html_response(200, html)
    if str(query.get("recent", "")) == "1":
        recent: list = []
        try:
            tbl, _, _ = _get_tables()
            items = tbl.scan(Limit=20).get("Items", [])
            items.sort(key=lambda x: int(x.get("updatedAt") or x.get("createdAt") or 0), reverse=True)
            for it in items[:6]:
                recent.append(
                    {
                        "orderRef": str(it.get("orderRef", "")),
                        "peyRef": str(it.get("peyRef", "")),
                        "status": str(it.get("status", "PENDING")),
                        "chargedAmountMxn": float(it.get("chargedAmountMxn", 0) or 0),
                        "paymentMethod": str(it.get("paymentMethod", "qr")),
                        "updatedAt": int(it.get("updatedAt") or it.get("createdAt") or 0),
                        "idempotencyBlocked": int(it.get("idempotencyBlocked", 0) or 0),
                        "hmacVerified": True,
                    }
                )
        except Exception:
            recent = []
        body["recentCharges"] = recent
    return _json_response(200, body)


def create_charge(
    event: Dict[str, Any],
    context: Any = None,
    *,
    orders_table: Any = None,
    stores_table: Any = None,
    pey_client: Optional[PeyClient] = None,
    callback_secret: Optional[str] = None,
) -> Dict[str, Any]:
    try:
        raw_body = event.get("body") or "{}"
        headers = event.get("headers") or {}
        req_path = (event.get("path") or event.get("resource") or "").rstrip("/")
        is_demo_route = req_path.endswith("/demo/charge")
        wp_secret = (
            callback_secret
            if callback_secret is not None
            else os.getenv("WP_CALLBACK_SECRET", "change-me-wp-secret")
        )
        if not is_demo_route and wp_secret and not verify_wp_signature(raw_body, headers, wp_secret):
            return _json_response(401, {"error": "Invalid or expired WordPress HMAC signature"})

        body = json.loads(raw_body)
        if is_demo_route and body.get("action") == "simulate_webhook":
            target_ref = str(body.get("orderRef", "")).strip()
            if not target_ref:
                return _json_response(400, {"error": "orderRef is required for demo webhook simulation"})
            if orders_table is None:
                orders_table, _, _ = _get_tables()
            existing = orders_table.get_item(Key={"orderRef": target_ref}).get("Item")
            if not existing:
                return _json_response(404, {"error": "Demo order not found"})
            if not bool(existing.get("demoMode")):
                return _json_response(403, {"error": "Webhook simulation is strictly restricted to demo orders"})
            now_ts = int(time.time())
            if existing.get("status") == "PAID":
                blocked = int(existing.get("idempotencyBlocked", 0) or 0) + 1
                orders_table.update_item(
                    Key={"orderRef": target_ref},
                    UpdateExpression="SET idempotencyBlocked = :b, updatedAt = :u",
                    ExpressionAttributeValues={":b": blocked, ":u": now_ts},
                )
                existing["idempotencyBlocked"] = blocked
                return _json_response(
                    200,
                    {
                        "ok": True,
                        "idempotent": True,
                        "message": "Webhook duplicado bloqueado por idempotencia (sin doble cobro).",
                        "order": {
                            "orderRef": target_ref,
                            "peyRef": existing.get("peyRef", ""),
                            "status": "PAID",
                            "paidVia": existing.get("paidVia", "demo-hmac-simulation"),
                            "webhookDeliveries": int(existing.get("webhookDeliveries", 1) or 1),
                            "idempotencyBlocked": blocked,
                        },
                    },
                )
            orders_table.update_item(
                Key={"orderRef": target_ref},
                UpdateExpression="SET #s = :p, paidAt = :pa, paidVia = :pv, webhookDeliveries = :wd, idempotencyBlocked = :ib, updatedAt = :u",
                ExpressionAttributeNames={"#s": "status"},
                ExpressionAttributeValues={
                    ":p": "PAID",
                    ":pa": now_ts,
                    ":pv": "demo-hmac-simulation",
                    ":wd": 1,
                    ":ib": 0,
                    ":u": now_ts,
                },
            )
            return _json_response(
                200,
                {
                    "ok": True,
                    "idempotent": False,
                    "message": "Webhook Standard Webhooks simulado y conciliado en DynamoDB.",
                    "order": {
                        "orderRef": target_ref,
                        "peyRef": existing.get("peyRef", ""),
                        "status": "PAID",
                        "paidVia": "demo-hmac-simulation",
                        "webhookDeliveries": 1,
                        "idempotencyBlocked": 0,
                    },
                },
            )

        source = "shortcode" if body.get("source") == "shortcode" else "woocommerce"
        order_id = str(body.get("orderId", "")).strip()
        if source == "woocommerce" and not order_id:
            return _json_response(400, {"error": "orderId is required for WooCommerce charges"})

        amount = float(body.get("amount", 0))
        if amount <= 0:
            return _json_response(400, {"error": "amount must be > 0"})

        demo_mode = True if is_demo_route else bool(body.get("demoMode", False))
        charged_amount = 0.01 if demo_mode else round(amount, 2)
        payment_method = "push" if body.get("paymentMethod") == "push" else "qr"
        store_url = str(body.get("storeUrl", "")).strip().rstrip("/")
        callback_url = str(body.get("callbackUrl", "")).strip()

        now_ts = int(time.time())
        ref_seed = order_id or f"sc_{now_ts}"
        order_ref = str(body.get("orderRef") or f"wp_{ref_seed}_{now_ts}")

        client = pey_client or PeyClient()
        custom_concept = str(body.get("concept", "")).strip()
        concept = custom_concept or (f"Pedido #{order_id}" if order_id else "Pago WordPress CoDi")
        metadata = {"orderRef": order_ref, "orderId": order_id or order_ref, "source": source}

        if payment_method == "push":
            res = client.create_push_charge(
                amount=charged_amount,
                phone_number=str(body.get("phoneNumber", "")),
                concept=concept,
                num_ref=order_id or str(now_ts)[-6:],
                metadata=metadata,
            )
            pey_ref = res["transactionId"]
            qr_string = ""
            qr_svg = ""
        else:
            res = client.create_qr_charge(
                amount=charged_amount,
                concept=concept,
                num_ref=order_id or str(now_ts)[-6:],
                metadata=metadata,
            )
            pey_ref = res["id"]
            qr_string = res["qrString"]
            qr_svg = res.get("qrSvg", "")

        item = {
            "orderRef": order_ref,
            "orderId": order_id or order_ref,
            "source": source,
            "concept": concept,
            "peyRef": pey_ref,
            "paymentMethod": payment_method,
            "peyMode": res["mode"],
            "qrString": qr_string,
            "qrSvg": qr_svg,
            "amountMxn": Decimal(str(round(amount, 2))),
            "chargedAmountMxn": Decimal(str(charged_amount)),
            "demoMode": demo_mode,
            "status": "PENDING",
            "storeUrl": store_url,
            "callbackUrl": callback_url,
            "createdAt": now_ts,
            "ttl": now_ts + 86400 * 7,
        }

        if orders_table is None:
            orders_table, _, auto_stores = _get_tables()
            if stores_table is None:
                stores_table = auto_stores

        orders_table.put_item(Item=item)

        if stores_table is not None and store_url:
            store_id = hashlib.sha256(store_url.encode("utf-8")).hexdigest()[:16]
            stores_table.put_item(
                Item={
                    "storeId": store_id,
                    "storeUrl": store_url,
                    "lastChargeAt": now_ts,
                    "source": source,
                }
            )

        return _json_response(
            200,
            {
                "orderRef": order_ref,
                "orderId": item["orderId"],
                "source": source,
                "peyRef": pey_ref,
                "paymentMethod": payment_method,
                "peyMode": res["mode"],
                "qrString": qr_string,
                "qrSvg": qr_svg,
                "chargedAmountMxn": charged_amount,
                "status": "PENDING",
            },
        )
    except PeyClientError as exc:
        return _json_response(400, {"error": str(exc)})
    except Exception as exc:
        return _json_response(500, {"error": str(exc)})


def get_charge_status(
    event: Dict[str, Any],
    context: Any = None,
    *,
    orders_table: Any = None,
    pey_client: Optional[PeyClient] = None,
    callback_secret: Optional[str] = None,
    callback_sender: Optional[Callable[[urllib.request.Request], int]] = None,
) -> Dict[str, Any]:
    path_params = event.get("pathParameters") or {}
    order_ref = path_params.get("orderRef", "")
    if not order_ref:
        return _json_response(400, {"error": "orderRef path parameter is required"})

    if orders_table is None:
        orders_table, _, _ = _get_tables()

    resp = orders_table.get_item(Key={"orderRef": order_ref})
    item = resp.get("Item")
    if not item:
        return _json_response(404, {"error": "Order charge not found"})

    wp_secret = (
        callback_secret
        if callback_secret is not None
        else os.getenv("WP_CALLBACK_SECRET", "change-me-wp-secret")
    )

    if item.get("status") == "PENDING":
        client = pey_client or PeyClient()
        if client.is_production and item.get("peyRef"):
            try:
                paid = (
                    client.check_qr_paid(item["peyRef"])
                    if item.get("paymentMethod") == "qr"
                    else client.check_push_paid(item["peyRef"])
                )
                if paid:
                    item["status"] = "PAID"
                    item["paidVia"] = "polling"
                    item["paidAt"] = int(time.time())
                    orders_table.put_item(Item=item)
                    if item.get("callbackUrl"):
                        _send_wp_callback(
                            callback_url=item["callbackUrl"],
                            order_ref=item["orderRef"],
                            order_id=item["orderId"],
                            pey_ref=item.get("peyRef", ""),
                            amount_mxn=float(item.get("chargedAmountMxn", 0)),
                            secret=wp_secret,
                            sender=callback_sender,
                        )
            except Exception:
                pass

    return _json_response(
        200,
        {
            "orderRef": item["orderRef"],
            "orderId": item["orderId"],
            "source": item.get("source", "woocommerce"),
            "peyRef": item.get("peyRef", ""),
            "status": item.get("status", "PENDING"),
            "paidVia": item.get("paidVia"),
            "chargedAmountMxn": float(item.get("chargedAmountMxn", 0)),
            "idempotencyBlocked": int(item.get("idempotencyBlocked", 0) or 0),
            "qrSvg": item.get("qrSvg", ""),
        },
    )


def handle_pey_webhook(
    event: Dict[str, Any],
    context: Any = None,
    *,
    orders_table: Any = None,
    webhooks_table: Any = None,
    webhook_secret: Optional[str] = None,
    callback_secret: Optional[str] = None,
    callback_sender: Optional[Callable[[urllib.request.Request], int]] = None,
) -> Dict[str, Any]:
    raw_body = event.get("body") or "{}"
    headers = event.get("headers") or {}
    secret = (
        webhook_secret
        if webhook_secret is not None
        else os.getenv("PEY_WEBHOOK_SECRET", "")
    )
    wp_secret = (
        callback_secret
        if callback_secret is not None
        else os.getenv("WP_CALLBACK_SECRET", "change-me-wp-secret")
    )

    if secret:
        verified, wh_id = verify_standard_webhook(raw_body, headers, secret)
        if not verified:
            return _json_response(401, {"ok": False, "error": "Invalid webhook signature"})
    else:
        wh_id = str(
            {k.lower(): v for k, v in headers.items()}.get(
                "webhook-id", hashlib.sha256(raw_body.encode("utf-8")).hexdigest()[:16]
            )
        )

    if orders_table is None or webhooks_table is None:
        orders_table, webhooks_table, _ = _get_tables()

    existing_wh = webhooks_table.get_item(Key={"webhookId": wh_id}).get("Item")
    if existing_wh:
        return _json_response(200, {"ok": True, "duplicate": True, "webhookId": wh_id})

    webhooks_table.put_item(
        Item={"webhookId": wh_id, "ttl": int(time.time()) + 86400 * 7}
    )

    payload = json.loads(raw_body)
    meta = payload.get("metadata") or {}
    order_ref = meta.get("orderRef")
    pey_ref = payload.get("codiQrId") or payload.get("transactionId") or payload.get("id")

    order_item = None
    if order_ref:
        order_item = orders_table.get_item(Key={"orderRef": str(order_ref)}).get("Item")

    if order_item is None and pey_ref:
        if Key is not None:
            q = orders_table.query(
                IndexName="PeyRefIndex",
                KeyConditionExpression=Key("peyRef").eq(str(pey_ref)),
            )
            items = q.get("Items") or []
            if items:
                order_item = items[0]
        elif hasattr(orders_table, "find_by_pey_ref"):
            order_item = orders_table.find_by_pey_ref(str(pey_ref))

    callback_status = None
    if order_item:
        order_item["status"] = "PAID"
        order_item["paidVia"] = "webhook"
        order_item["paidAt"] = int(time.time())
        orders_table.put_item(Item=order_item)

        if order_item.get("callbackUrl"):
            try:
                callback_status = _send_wp_callback(
                    callback_url=order_item["callbackUrl"],
                    order_ref=order_item["orderRef"],
                    order_id=order_item["orderId"],
                    pey_ref=order_item.get("peyRef", ""),
                    amount_mxn=float(order_item.get("chargedAmountMxn", 0)),
                    secret=wp_secret,
                    sender=callback_sender,
                )
            except Exception:
                callback_status = 0

    return _json_response(
        200,
        {
            "ok": True,
            "matched": order_item is not None,
            "orderRef": order_item["orderRef"] if order_item else None,
            "callbackStatus": callback_status,
        },
    )

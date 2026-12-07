#!/usr/bin/env python3
"""
Servidor local de desarrollo para probar el plugin de WordPress / WooCommerce
sin necesidad de desplegar a AWS todavía. Ejecuta exactamente los mismos handlers
de AWS Lambda (`handlers.py`) respaldados por almacenamiento en memoria tipo DynamoDB.
"""

import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

LAMBDAS_DIR = str(Path(__file__).resolve().parent / "lambdas")
if LAMBDAS_DIR not in sys.path:
    sys.path.insert(0, LAMBDAS_DIR)

from handlers import (  # noqa: E402
    _send_wp_callback,
    create_charge,
    get_charge_status,
    handle_pey_webhook,
    health_check,
)
from pey_client import PeyClient  # noqa: E402


class LocalMemoryTable:
    def __init__(self, key_name: str):
        self.key_name = key_name
        self.rows = {}

    def put_item(self, Item):
        self.rows[Item[self.key_name]] = dict(Item)

    def get_item(self, Key):
        item = self.rows.get(Key[self.key_name])
        return {"Item": dict(item)} if item is not None else {}

    def find_by_pey_ref(self, pey_ref: str):
        for item in self.rows.values():
            if item.get("peyRef") == pey_ref:
                return dict(item)
        return None


ORDERS_TABLE = LocalMemoryTable("orderRef")
WEBHOOKS_TABLE = LocalMemoryTable("webhookId")
STORES_TABLE = LocalMemoryTable("storeId")
PEY_CLIENT = PeyClient()
WP_SECRET = os.getenv("WP_CALLBACK_SECRET", "change-me-wp-secret")


class LambdaProxyHandler(BaseHTTPRequestHandler):
    def _send_lambda_response(self, res: dict):
        status = int(res.get("statusCode", 200))
        headers = res.get("headers") or {}
        body = (res.get("body") or "").encode("utf-8")
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header(
            "Access-Control-Allow-Headers",
            "Content-Type,X-Pey-Wp-Secret,X-Pey-Wp-Signature,X-Pey-Wp-Timestamp,Authorization",
        )
        self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path.rstrip("/") or "/"
        headers = dict(self.headers.items())
        if path == "/health":
            res = health_check({"headers": headers}, pey_client=PEY_CLIENT, callback_secret=WP_SECRET)
            self._send_lambda_response(res)
            return

        if path.startswith("/charges/"):
            order_ref = path[len("/charges/") :]
            res = get_charge_status(
                {"pathParameters": {"orderRef": order_ref}, "headers": headers},
                orders_table=ORDERS_TABLE,
                pey_client=PEY_CLIENT,
                callback_secret=WP_SECRET,
            )
            self._send_lambda_response(res)
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        path = urlparse(self.path).path.rstrip("/")
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw_body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        headers = dict(self.headers.items())

        if path == "/charges":
            res = create_charge(
                {"body": raw_body, "headers": headers},
                orders_table=ORDERS_TABLE,
                stores_table=STORES_TABLE,
                pey_client=PEY_CLIENT,
                callback_secret=WP_SECRET,
            )
            self._send_lambda_response(res)
            return

        if path == "/webhooks/pey":
            res = handle_pey_webhook(
                {"body": raw_body, "headers": headers},
                orders_table=ORDERS_TABLE,
                webhooks_table=WEBHOOKS_TABLE,
                callback_secret=WP_SECRET,
            )
            self._send_lambda_response(res)
            return

        if path.startswith("/dev/simulate-pay/"):
            order_ref = path[len("/dev/simulate-pay/") :]
            item = ORDERS_TABLE.get_item({"orderRef": order_ref}).get("Item")
            if not item:
                self._send_lambda_response(
                    {"statusCode": 404, "headers": {"Content-Type": "application/json"}, "body": '{"error":"Not found"}'}
                )
                return
            item["status"] = "PAID"
            item["paidVia"] = "simulation"
            item["paidAt"] = int(time.time())
            ORDERS_TABLE.put_item(item)
            cb_status = None
            if item.get("callbackUrl"):
                try:
                    cb_status = _send_wp_callback(
                        callback_url=item["callbackUrl"],
                        order_ref=item["orderRef"],
                        order_id=item["orderId"],
                        pey_ref=item.get("peyRef", ""),
                        amount_mxn=float(item.get("chargedAmountMxn", 0)),
                        secret=WP_SECRET,
                    )
                except Exception:
                    cb_status = 0
            self._send_lambda_response(
                {
                    "statusCode": 200,
                    "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
                    "body": json.dumps({"ok": True, "orderRef": order_ref, "status": "PAID", "callbackStatus": cb_status}),
                }
            )
            return

        self.send_response(404)
        self.end_headers()


def main():
    port = int(os.getenv("LOCAL_API_PORT", "8787"))
    server = ThreadingHTTPServer(("127.0.0.1", port), LambdaProxyHandler)
    print(f"pey WordPress Bounty local API running on http://127.0.0.1:{port} (mode={'production' if PEY_CLIENT.is_production else 'sandbox'})", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()

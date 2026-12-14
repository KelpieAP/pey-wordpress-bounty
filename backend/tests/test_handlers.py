import base64
import hashlib
import hmac
import json
import sys
import time
import unittest
from pathlib import Path

LAMBDAS_DIR = str(Path(__file__).resolve().parent.parent / "lambdas")
LAYER_DIR = str(Path(__file__).resolve().parent.parent / "layer" / "python")
for p in (LAMBDAS_DIR, LAYER_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from handlers import create_charge, get_charge_status, handle_pey_webhook, health_check  # noqa: E402
from pey_client import PeyClient, sign_wp_payload, verify_standard_webhook  # noqa: E402


class InMemoryTable:
    def __init__(self, key_name: str):
        self.key_name = key_name
        self.rows = {}

    def put_item(self, Item):
        self.rows[Item[self.key_name]] = dict(Item)

    def get_item(self, Key):
        k = Key[self.key_name]
        item = self.rows.get(k)
        return {"Item": dict(item)} if item is not None else {}

    def update_item(self, Key, UpdateExpression="", ExpressionAttributeValues=None, **_kwargs):
        k = Key[self.key_name]
        item = self.rows.get(k)
        if item is None:
            return
        vals = ExpressionAttributeValues or {}
        if ":p" in vals:
            item["status"] = vals[":p"]
        if ":pa" in vals:
            item["paidAt"] = vals[":pa"]
        if ":pv" in vals:
            item["paidVia"] = vals[":pv"]
        if ":wd" in vals:
            item["webhookDeliveries"] = vals[":wd"]
        if ":ib" in vals:
            item["idempotencyBlocked"] = vals[":ib"]
        if ":b" in vals:
            item["idempotencyBlocked"] = vals[":b"]
        if ":u" in vals:
            item["updatedAt"] = vals[":u"]

    def find_by_pey_ref(self, pey_ref: str):
        for item in self.rows.values():
            if item.get("peyRef") == pey_ref:
                return dict(item)
        return None


def sign_test_webhook(wh_id: str, ts: int, body: str, raw_secret_bytes: bytes) -> str:
    signed = f"{wh_id}.{ts}.{body}".encode("utf-8")
    sig = base64.b64encode(hmac.new(raw_secret_bytes, signed, hashlib.sha256).digest()).decode(
        "ascii"
    )
    return f"v1,{sig}"


def signed_wp_event(payload: dict, secret: str) -> dict:
    raw = json.dumps(payload)
    ts = str(int(time.time()))
    sig = sign_wp_payload(raw, ts, secret)
    return {
        "body": raw,
        "headers": {
            "X-Pey-Wp-Timestamp": ts,
            "X-Pey-Wp-Signature": sig,
        },
    }


class TestWordPressBountyHandlers(unittest.TestCase):
    def setUp(self):
        self.orders = InMemoryTable("orderRef")
        self.webhooks = InMemoryTable("webhookId")
        self.stores = InMemoryTable("storeId")
        self.client = PeyClient(api_key="", webhook_secret="")
        self.wp_secret = "wp-shared-secret"

    def test_health_check_auth(self):
        unauth = health_check({}, pey_client=self.client, callback_secret=self.wp_secret)
        self.assertEqual(unauth["statusCode"], 200)
        self.assertFalse(json.loads(unauth["body"])["authenticated"])

        auth = health_check(
            {"headers": {"X-Pey-Wp-Secret": self.wp_secret}},
            pey_client=self.client,
            callback_secret=self.wp_secret,
        )
        data = json.loads(auth["body"])
        self.assertTrue(data["ok"])
        self.assertTrue(data["authenticated"])

    def test_rejects_unsigned_or_bad_signature(self):
        res = create_charge(
            {"body": json.dumps({"orderId": "1041", "amount": 100.0}), "headers": {}},
            orders_table=self.orders,
            pey_client=self.client,
            callback_secret=self.wp_secret,
        )
        self.assertEqual(res["statusCode"], 401)

    def test_create_qr_charge_demo_mode_and_svg(self):
        event = signed_wp_event(
            {
                "orderId": "1042",
                "amount": 499.00,
                "demoMode": True,
                "paymentMethod": "qr",
                "storeUrl": "https://mitienda.example",
                "callbackUrl": "https://mitienda.example/wp-json/pey-codi/v1/confirm",
            },
            self.wp_secret,
        )
        res = create_charge(
            event,
            orders_table=self.orders,
            stores_table=self.stores,
            pey_client=self.client,
            callback_secret=self.wp_secret,
        )
        self.assertEqual(res["statusCode"], 200)
        data = json.loads(res["body"])
        self.assertEqual(data["orderId"], "1042")
        self.assertEqual(data["chargedAmountMxn"], 0.01)
        self.assertEqual(data["status"], "PENDING")
        self.assertTrue(data["qrString"])
        self.assertIn("<svg", data["qrSvg"])
        self.assertEqual(len(self.stores.rows), 1)

        status_res = get_charge_status(
            {"pathParameters": {"orderRef": data["orderRef"]}},
            orders_table=self.orders,
            pey_client=self.client,
        )
        self.assertEqual(status_res["statusCode"], 200)
        self.assertEqual(json.loads(status_res["body"])["status"], "PENDING")

    def test_create_push_charge_and_shortcode_charge(self):
        push_event = signed_wp_event(
            {
                "orderId": "1043",
                "amount": 120.00,
                "paymentMethod": "push",
                "phoneNumber": "5512345678",
            },
            self.wp_secret,
        )
        res = create_charge(
            push_event,
            orders_table=self.orders,
            pey_client=self.client,
            callback_secret=self.wp_secret,
        )
        self.assertEqual(res["statusCode"], 200)
        data = json.loads(res["body"])
        self.assertEqual(data["paymentMethod"], "push")
        self.assertEqual(data["chargedAmountMxn"], 120.0)

        sc_event = signed_wp_event(
            {
                "source": "shortcode",
                "concept": "Donacion Cafe",
                "amount": 50.00,
                "paymentMethod": "qr",
            },
            self.wp_secret,
        )
        sc_res = create_charge(
            sc_event,
            orders_table=self.orders,
            pey_client=self.client,
            callback_secret=self.wp_secret,
        )
        self.assertEqual(sc_res["statusCode"], 200)
        sc_data = json.loads(sc_res["body"])
        self.assertEqual(sc_data["source"], "shortcode")
        self.assertIn("<svg", sc_data["qrSvg"])

    def test_verify_standard_webhook_and_idempotent_callback(self):
        create_res = create_charge(
            signed_wp_event(
                {
                    "orderId": "2099",
                    "orderRef": "wp_2099_fixed",
                    "amount": 250.0,
                    "paymentMethod": "qr",
                    "callbackUrl": "https://shop.example/wp-json/pey-codi/v1/confirm",
                },
                self.wp_secret,
            ),
            orders_table=self.orders,
            pey_client=self.client,
            callback_secret=self.wp_secret,
        )
        created = json.loads(create_res["body"])

        raw_key = b"super-secret-bounty-key-32-bytes"
        whsec = "whsec_" + base64.b64encode(raw_key).decode("ascii")
        wh_id = "msg_test_001"
        ts = int(time.time())
        wh_body = json.dumps(
            {
                "type": "codi.qr.payment_received",
                "codiQrId": created["peyRef"],
                "metadata": {"orderRef": "wp_2099_fixed"},
            }
        )
        sig = sign_test_webhook(wh_id, ts, wh_body, raw_key)
        headers = {
            "webhook-id": wh_id,
            "webhook-timestamp": str(ts),
            "webhook-signature": sig,
        }

        bad_ok, _ = verify_standard_webhook(
            wh_body, {**headers, "webhook-signature": "v1,invalid"}, whsec, now_ts=ts
        )
        self.assertFalse(bad_ok)

        callbacks_sent = []

        def fake_sender(req):
            callbacks_sent.append(
                {
                    "url": req.full_url,
                    "sig": req.get_header("X-pey-wp-signature"),
                    "body": json.loads(req.data.decode("utf-8")),
                }
            )
            return 200

        wh_res = handle_pey_webhook(
            {"body": wh_body, "headers": headers},
            orders_table=self.orders,
            webhooks_table=self.webhooks,
            webhook_secret=whsec,
            callback_secret=self.wp_secret,
            callback_sender=fake_sender,
        )
        self.assertEqual(wh_res["statusCode"], 200)
        wh_data = json.loads(wh_res["body"])
        self.assertTrue(wh_data["matched"])
        self.assertEqual(wh_data["callbackStatus"], 200)
        self.assertEqual(len(callbacks_sent), 1)
        self.assertEqual(self.orders.rows["wp_2099_fixed"]["status"], "PAID")

        dup_res = handle_pey_webhook(
            {"body": wh_body, "headers": headers},
            orders_table=self.orders,
            webhooks_table=self.webhooks,
            webhook_secret=whsec,
            callback_secret=self.wp_secret,
            callback_sender=fake_sender,
        )
        self.assertTrue(json.loads(dup_res["body"])["duplicate"])
        self.assertEqual(len(callbacks_sent), 1)

    def test_health_html_and_demo_simulate_webhook_idempotency(self):
        html_res = health_check(
            {"path": "/health", "headers": {"Accept": "text/html"}},
            pey_client=self.client,
            callback_secret=self.wp_secret,
        )
        self.assertEqual(html_res["statusCode"], 200)
        self.assertIn("text/html", html_res["headers"]["Content-Type"])
        self.assertIn("Salud AWS", html_res["body"])

        # Create a demo charge and simulate webhook + duplicate idempotency
        demo_res = create_charge(
            {
                "path": "/demo/charge",
                "body": json.dumps({"orderId": "1041", "amount": 349, "paymentMethod": "qr", "demoMode": True}),
                "headers": {},
            },
            orders_table=self.orders,
            pey_client=self.client,
            callback_secret=self.wp_secret,
        )
        self.assertEqual(demo_res["statusCode"], 200)
        demo_ref = json.loads(demo_res["body"])["orderRef"]

        sim1 = create_charge(
            {"path": "/demo/charge", "body": json.dumps({"action": "simulate_webhook", "orderRef": demo_ref}), "headers": {}},
            orders_table=self.orders,
            pey_client=self.client,
            callback_secret=self.wp_secret,
        )
        self.assertEqual(sim1["statusCode"], 200)
        self.assertFalse(json.loads(sim1["body"])["idempotent"])
        self.assertEqual(self.orders.rows[demo_ref]["status"], "PAID")

        sim2 = create_charge(
            {"path": "/demo/charge", "body": json.dumps({"action": "simulate_webhook", "orderRef": demo_ref}), "headers": {}},
            orders_table=self.orders,
            pey_client=self.client,
            callback_secret=self.wp_secret,
        )
        self.assertEqual(sim2["statusCode"], 200)
        self.assertTrue(json.loads(sim2["body"])["idempotent"])
        self.assertEqual(self.orders.rows[demo_ref]["idempotencyBlocked"], 1)


if __name__ == "__main__":
    unittest.main()

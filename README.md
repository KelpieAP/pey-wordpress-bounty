# pey CoDi® para WordPress y WooCommerce (AWS CDK Bounty)

[![CI](https://github.com/KelpieAP/pey-wordpress-bounty/actions/workflows/ci.yml/badge.svg)](https://github.com/KelpieAP/pey-wordpress-bounty/actions/workflows/ci.yml)

Pasarela de pago **CoDi® ($0 comisión)** para **WordPress y WooCommerce** respaldada 100% por el stack requerido para los bounties de **pey** en Hackatón México 2026: **AWS CDK + AWS Lambda (Python 3.12) + API Gateway + DynamoDB**.

- **Video Demo (YouTube):** https://youtu.be/AEXcW7Mq4J8
- **Demo en vivo (AWS):** https://43vg4hykh2.execute-api.us-east-1.amazonaws.com/prod/
- **Descargar Plugin (`v1.1.0 .zip`):** https://github.com/KelpieAP/pey-wordpress-bounty/releases/download/v1.1.0/pey-codi-woocommerce.zip
- **Health Check AWS:** https://43vg4hykh2.execute-api.us-east-1.amazonaws.com/prod/health

## Para el Jurado (Verificación en 30 segundos)

1. Abre la **[Demo en vivo en AWS](https://43vg4hykh2.execute-api.us-east-1.amazonaws.com/prod/)** y presiona **Pagar pedido con CoDi® ($0.01 MXN)** para invocar API Gateway + Lambda Python y generar un QR CoDi® real en `<svg>` (también puedes probar **CoDi® Push**).
2. Observa la telemetría de polling en vivo contra DynamoDB (`GET /charges/{orderRef}`), o presiona **Simular Webhook pey (Demo)** → **Probar Idempotencia** para validar la transición `PENDING → PAID` y el bloqueo anti-duplicados.
3. Haz clic en **Salud AWS** para inspeccionar el estado de producción, DynamoDB y Standard Webhooks (`whsec_`).

## Características principales

- **100% Serverless en AWS:**
  - **Amazon DynamoDB (Pay-Per-Request + TTL):**
    - `pey-wp-codi-orders` (PK `orderRef`, GSI `PeyRefIndex` sobre `peyRef` para reconciliación instantánea).
    - `pey-wp-codi-webhooks` (PK `webhookId`, idempotencia criptográfica con expiración automática).
    - `pey-wp-codi-stores` (PK `storeId`, registro de tiendas WordPress conectadas).
  - **4 funciones AWS Lambda (Python 3.12):** `health_check` (`GET /health`), `create_charge` (`POST /charges`), `get_charge_status` (`GET /charges/{orderRef}`), `handle_pey_webhook` (`POST /webhooks/pey`), con `LogGroup` retenido a 30 días.
  - **Amazon API Gateway (REST API):** CORS habilitado y throttling configurado (`50 req/s`, ráfaga `100`).
- **Seguridad de extremo a extremo:**
  - Las peticiones `POST /charges` desde WordPress van firmadas con `HMAC-SHA256` (`X-Pey-Wp-Timestamp` + `X-Pey-Wp-Signature`) y tolerancia anti-replay de 300 s.
  - Los webhooks entrantes de `pey` se validan con **Standard Webhooks (`whsec_`)** en Python puro antes de actualizar DynamoDB.
  - **Código QR en SVG puro:** generado localmente con `segno` dentro de Python Lambda (cero envío de payloads CoDi® a generadores QR externos).
- **Plugin WordPress / WooCommerce completo (`v1.1.0`):**
  - **Checkout Clásico** y **WooCommerce Checkout Blocks** (Gutenberg).
  - Compatibilidad declarada con **HPOS** (`custom_order_tables`).
  - **Metabox en órdenes** con botón *"Verificar pago ahora"* + diagnóstico 1 clic (*Probar conexión con AWS API Gateway*).
  - **Shortcode `[pey_codi_pay amount="100" concept="Servicio"]`** para cobrar con CoDi® en cualquier página de WordPress aun sin WooCommerce.

## Arquitectura Serverless

```mermaid
sequenceDiagram
    participant C as Cliente WordPress / WooCommerce
    participant WP as Plugin PHP + JS
    participant APIGW as Amazon API Gateway
    participant L as AWS Lambda (Python 3.12)
    participant DDB as Amazon DynamoDB
    participant P as pey API (CoDi®)

    C->>WP: Elige CoDi® (QR o Push) en Checkout o Shortcode
    WP->>APIGW: POST /charges (firmado HMAC-SHA256)
    APIGW->>L: handlers.create_charge
    L->>P: POST /codi/qr o /codi/pn
    P-->>L: qrString o transactionId
    L->>DDB: PutItem pey-wp-codi-orders + pey-wp-codi-stores
    L-->>WP: Retorna orderRef + SVG QR local (<svg>)
    WP-->>C: Muestra QR SVG inline o espera Push (polling GET /charges/{orderRef})
    C->>P: Aprueba pago CoDi® ($0 comisión)
    P->>APIGW: POST /webhooks/pey (Standard Webhooks whsec_)
    APIGW->>L: handlers.handle_pey_webhook
    L->>DDB: Verifica firma, deduplica webhookId y marca PAID
    L->>WP: POST /wp-json/pey-codi/v1/confirm (HMAC-SHA256)
    WP-->>C: $order->payment_complete() automático
```

## Pruebas locales (sin cuenta de AWS)

```powershell
# 1. Crear entorno virtual e instalar dependencias CDK + segno
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r infra\requirements.txt
python scripts\build_lambda_layer.py

# 2. Pruebas unitarias de Python Lambdas (handlers, HMAC, webhooks, QR SVG)
py -m unittest discover -s backend/tests -v

# 3. Pruebas de aserciones de infraestructura AWS CDK
python -m unittest discover -s infra/tests -v

# 4. Sintetizar CloudFormation con AWS CDK
cd infra
npx --yes aws-cdk synth

# 5. Validar sintaxis PHP y generar dist/pey-codi-woocommerce.zip
cd ..
python scripts\build_plugin_zip.py

# 6. Levantar API Lambda local en http://127.0.0.1:8787 para probar WordPress
python backend\local_server.py
```

## Despliegue a producción en AWS

```bash
cd infra
cdk bootstrap
cdk deploy \
  -c peyApiKey="sk_live_TU_LLAVE_PEY" \
  -c peyWebhookSecret="whsec_TU_SECRETO" \
  -c wpCallbackSecret="un-secreto-largo-compartido"
```

1. Registra el output `PeyWebhookUrl` en `portal.pey.mx`.
2. Sube `dist/pey-codi-woocommerce.zip` en **WordPress → Plugins → Añadir nuevo → Subir plugin**.
3. En **WooCommerce → Ajustes → Pagos → CoDi® (pey)** pega `ApiBaseUrl` + `WP_CALLBACK_SECRET` y presiona **Probar conexión con AWS API Gateway**.

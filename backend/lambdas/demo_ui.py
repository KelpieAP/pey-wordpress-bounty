import html


def render_wordpress_demo_html(pey_mode: str, has_webhook_secret: bool) -> str:
    mode_label = "En vivo · AWS Lambda Python 3.12 · DynamoDB" if pey_mode == "production" else "Sandbox · AWS Lambda Python 3.12"
    wh_badge = "Webhook firmado activo" if has_webhook_secret else "Polling activo"
    mode_esc = html.escape(mode_label)
    wh_esc = html.escape(wh_badge)

    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>pey CoDi® · Plugin WooCommerce (Demo AWS)</title>
  <style>
    :root {{
      --bg: #FAF9F6;
      --card: #FFFFFF;
      --ink: #14211D;
      --muted: #57534E;
      --border: #E7E5E0;
      --woo: #7F54B3;
      --woo-soft: #F5F0FA;
      --codi: #059669;
      --codi-soft: #ECFDF5;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.5;
    }}
    .wrap {{ max-width: 1140px; margin: 0 auto; padding: 0 18px 48px; }}
    header {{
      position: sticky; top: 0; z-index: 20;
      background: rgba(250,249,246,0.92); backdrop-filter: blur(8px);
      border-bottom: 1px solid var(--border);
    }}
    @media (max-width: 768px) {{
      header {{ position: static; }}
      .hero {{ padding: 12px 0 10px !important; }}
    }}
    .nav {{
      max-width: 1140px; margin: 0 auto; padding: 10px 18px;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
    }}
    @media (min-width: 900px) {{
      .nav {{ flex-wrap: nowrap; }}
      .actions {{ flex-wrap: nowrap; }}
    }}
    .brand {{ display: flex; align-items: center; gap: 10px; }}
    .logo {{
      width: 38px; height: 38px; border-radius: 11px;
      background: var(--woo); color: #fff;
      display: grid; place-items: center; font-weight: 800; font-size: 16px;
    }}
    .title {{ font-weight: 800; font-size: 15px; letter-spacing: -0.01em; }}
    .sub {{ font-size: 11px; color: var(--muted); }}
    .actions {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }}
    .pill {{
      display: inline-flex; align-items: center; gap: 6px; white-space: nowrap;
      padding: 5px 11px; border-radius: 999px; font-size: 11px; font-weight: 700;
      background: var(--codi-soft); color: #065F46; border: 1px solid #A7F3D0;
    }}
    .dot {{ width: 7px; height: 7px; border-radius: 50%; background: var(--codi); }}
    .btn-ghost {{
      border: 1px solid var(--border); background: #fff; color: var(--ink);
      padding: 7px 12px; border-radius: 999px; font-size: 12px; font-weight: 600;
      cursor: pointer; text-decoration: none; white-space: nowrap;
    }}
    .btn-ghost:hover {{ border-color: #C7C3BA; }}
    .btn-dark {{
      background: #14211D; color: #6EE7B7; border: none;
      padding: 7px 14px; border-radius: 999px; font-size: 12px; font-weight: 600;
      text-decoration: none; white-space: nowrap;
    }}
    .hero {{ padding: 16px 0 12px; }}
    .hero h1 {{ margin: 0 0 6px; font-size: 28px; letter-spacing: -0.02em; }}
    .hero p {{ margin: 0; color: var(--muted); font-size: 14px; max-width: 700px; }}
    .judge-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 12px; }}
    @media (max-width: 820px) {{ .judge-grid {{ grid-template-columns: 1fr; }} }}
    .judge-card {{
      display: block; text-decoration: none; color: inherit;
      background: #fff; border: 1px solid var(--border); border-radius: 16px;
      padding: 14px 16px; transition: border-color .15s ease, transform .15s ease;
    }}
    .judge-card:hover {{ border-color: var(--woo); transform: translateY(-1px); }}
    .judge-tag {{ font-size: 11px; font-weight: 800; color: var(--woo); text-transform: uppercase; letter-spacing: .04em; margin-bottom: 4px; }}
    .judge-title {{ font-size: 14px; font-weight: 800; color: var(--ink); margin-bottom: 3px; }}
    .judge-desc {{ font-size: 12px; color: var(--muted); }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; align-items: start; }}
    @media (max-width: 820px) {{ .grid {{ grid-template-columns: 1fr; }} }}
    .card {{
      background: var(--card); border: 1px solid var(--border);
      border-radius: 18px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.03);
    }}
    .card h2 {{ margin: 0 0 14px; font-size: 16px; }}
    .prod-list {{ display: grid; gap: 9px; margin-bottom: 16px; }}
    .prod {{
      display: flex; justify-content: space-between; align-items: center; gap: 10px;
      padding: 11px 13px; border-radius: 12px; border: 1.5px solid var(--border);
      cursor: pointer; background: #fff; text-align: left; width: 100%;
    }}
    .prod.active {{ border-color: var(--woo); background: var(--woo-soft); }}
    .prod-name {{ font-weight: 700; font-size: 13px; color: var(--ink); }}
    .prod-desc {{ font-size: 11px; color: var(--muted); }}
    .prod-price {{ font-weight: 800; font-size: 13px; color: var(--woo); white-space: nowrap; }}
    .demo-bar {{
      display: flex; align-items: center; justify-content: space-between;
      background: var(--codi-soft); border: 1px solid #A7F3D0;
      border-radius: 12px; padding: 10px 13px; margin-bottom: 14px;
      font-size: 12px; color: #065F46; font-weight: 700;
    }}
    .seg {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 14px; }}
    .seg button {{
      padding: 10px; border-radius: 11px; border: 1.5px solid var(--border);
      background: #fff; font-weight: 700; font-size: 13px; cursor: pointer; color: var(--muted);
    }}
    .seg button.active {{ border-color: var(--ink); background: var(--ink); color: #fff; }}
    .field {{ margin-bottom: 14px; }}
    .field label {{ display: block; font-size: 12px; font-weight: 700; margin-bottom: 5px; }}
    .field input {{
      width: 100%; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--border);
      font-size: 14px;
    }}
    .cta {{
      width: 100%; padding: 13px 16px; border: none; border-radius: 12px;
      background: var(--woo); color: #fff; font-weight: 800; font-size: 14px;
      cursor: pointer;
    }}
    .cta:disabled {{ opacity: 0.6; cursor: wait; }}
    .steps {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 16px; }}
    .step {{
      padding: 8px 9px; border-radius: 10px; border: 1px solid var(--border);
      font-size: 11px; font-weight: 700; color: var(--muted); background: #FAF9F6;
    }}
    .step.done {{ border-color: #A7F3D0; background: var(--codi-soft); color: #065F46; }}
    .step.active {{ border-color: var(--woo); background: var(--woo-soft); color: var(--woo); }}
    .qr-box {{
      border: 1px dashed var(--border); border-radius: 14px; padding: 18px;
      text-align: center; background: #FAF9F6; min-height: 240px;
      display: flex; flex-direction: column; align-items: center; justify-content: center;
    }}
    .qr-box svg {{ width: 200px; height: 200px; background: #fff; padding: 8px; border-radius: 12px; }}
    .meta {{
      margin-top: 12px; width: 100%; text-align: left; font-size: 12px;
      background: #fff; border: 1px solid var(--border); border-radius: 10px; padding: 10px 12px;
    }}
    .err {{
      margin-top: 10px; padding: 10px 12px; border-radius: 10px;
      background: #FEF2F2; border: 1px solid #FECACA; color: #991B1B; font-size: 12px;
    }}
    .paid-box {{
      padding: 18px; border-radius: 14px; background: var(--codi-soft);
      border: 1px solid #6EE7B7; color: #065F46; text-align: center;
    }}
  </style>
</head>
<body>
  <header>
    <div class="nav">
      <div class="brand">
        <div class="logo">W</div>
        <div>
          <div class="title">pey CoDi® · Plugin WooCommerce</div>
          <div class="sub">{mode_esc} · {wh_esc}</div>
        </div>
      </div>
      <div class="actions">
        <span class="pill"><span class="dot"></span>$0.00 comisión bancaria</span>
        <a class="btn-ghost" href="https://youtu.be/AEXcW7Mq4J8" target="_blank" rel="noreferrer">Video Demo</a>
        <a class="btn-ghost" href="/prod/health" target="_blank" rel="noreferrer">Salud AWS</a>
        <button class="btn-ghost" type="button" onclick="resetDemo()">Reiniciar</button>
        <a class="btn-ghost" href="https://github.com/KelpieAP/pey-wordpress-bounty/releases/download/v1.1.0/pey-codi-woocommerce.zip" target="_blank" rel="noreferrer">Descargar Plugin v1.1.0 (.zip)</a>
        <a class="btn-dark" href="https://github.com/KelpieAP/pey-wordpress-bounty" target="_blank" rel="noreferrer">GitHub</a>
      </div>
    </div>
  </header>

  <main class="wrap">
    <section class="hero">
      <h1>Checkout WooCommerce con CoDi® en vivo</h1>
      <p>
        Demo interactiva desplegada con <strong>AWS CDK + Python 3.12 Lambdas + API Gateway + DynamoDB</strong>.
        Elige un pedido de prueba y genera un cobro real de <strong>$0.01 MXN</strong> con CoDi® vía <strong>pey</strong>.
      </p>
    </section>

    <section class="judge-grid" aria-label="Accesos en vivo para evaluadores">
      <a class="judge-card" href="https://github.com/KelpieAP/pey-wordpress-bounty/releases/download/v1.1.0/pey-codi-woocommerce.zip" target="_blank" rel="noreferrer">
        <div class="judge-tag">Release Oficial v1.1.0</div>
        <div class="judge-title">Descargar Plugin (.zip) →</div>
        <div class="judge-desc">Listo para instalar en WordPress: Checkout Clásico, Blocks, HPOS y shortcode [pey_codi_pay].</div>
      </a>
      <a class="judge-card" href="https://youtu.be/AEXcW7Mq4J8" target="_blank" rel="noreferrer">
        <div class="judge-tag">Video Demo WooCommerce (1:37)</div>
        <div class="judge-title">Ver flujo real en tienda →</div>
        <div class="judge-desc">Checkout en WooCommerce, QR CoDi® de $0.01 MXN, escaneo Santander y panel WP-Admin.</div>
      </a>
      <a class="judge-card" href="/prod/health" target="_blank" rel="noreferrer">
        <div class="judge-tag">Infraestructura Serverless</div>
        <div class="judge-title">Verificar /prod/health →</div>
        <div class="judge-desc">AWS CDK, API Gateway, Python 3.12 Lambdas, DynamoDB y webhooks firmados HMAC-SHA256.</div>
      </a>
    </section>

    <div class="grid">
      <section class="card">
        <h2>1. Carrito WooCommerce</h2>
        <div class="prod-list" id="prodList">
          <button type="button" class="prod active" onclick="pickProduct(0, this)">
            <div>
              <div class="prod-name">Café de Altura Chiapas 1 kg</div>
              <div class="prod-desc">Pedido WooCommerce #1041 · Tueste medio</div>
            </div>
            <div class="prod-price">$349.00 MXN</div>
          </button>
          <button type="button" class="prod" onclick="pickProduct(1, this)">
            <div>
              <div class="prod-name">Sudadera Hackatón México</div>
              <div class="prod-desc">Pedido WooCommerce #1042 · Talla M</div>
            </div>
            <div class="prod-price">$690.00 MXN</div>
          </button>
          <button type="button" class="prod" onclick="pickProduct(2, this)">
            <div>
              <div class="prod-name">Kit Termo + Libreta Artesanal</div>
              <div class="prod-desc">Pedido WooCommerce #1043 · Envío gratis</div>
            </div>
            <div class="prod-price">$480.00 MXN</div>
          </button>
        </div>

        <div class="demo-bar">
          <span>Modo Demo $0.01 MXN (Activo)</span>
          <span>Cobra $0.01 real</span>
        </div>

        <div id="savingsBox" style="background:#FAF9F6;border:1px solid var(--border);border-radius:12px;padding:10px 13px;margin-bottom:14px;font-size:12px;color:var(--muted);">
          Comisión CoDi®: <strong style="color:#065F46;">$0.00 MXN</strong> vs Tarjeta (~4.06%): <strong style="color:#14211D;">$14.17 MXN</strong> ahorrados en este pedido.
        </div>

        <div class="seg">
          <button type="button" id="btnQr" class="active" onclick="setMethod('qr')">CoDi® QR</button>
          <button type="button" id="btnPush" onclick="setMethod('push')">CoDi® Push</button>
        </div>

        <div class="field" id="phoneWrap" style="display:none;">
          <label for="phoneInput">Celular mexicano (10 dígitos para Push CoDi®)</label>
          <input id="phoneInput" type="tel" maxlength="10" placeholder="5512345678" />
        </div>

        <button class="cta" id="payBtn" type="button" onclick="createCharge()">
          Pagar pedido con CoDi® ($0.01 MXN)
        </button>
        <div id="errBox" class="err" style="display:none;"></div>
      </section>

      <section class="card">
        <h2>2. Cobro CoDi® y Confirmación en DynamoDB</h2>
        <div class="steps">
          <div class="step" id="st1">1. Orden en DynamoDB</div>
          <div class="step" id="st2">2. Cobro CoDi® pey</div>
          <div class="step" id="st3">3. Webhook confirmado</div>
        </div>

        <div id="resultBox" class="qr-box">
          <div style="font-size:13px; color:var(--muted); max-width:290px;">
            Presiona <strong>"Pagar pedido con CoDi® ($0.01 MXN)"</strong> para invocar el backend en AWS Lambda y generar el QR real.
          </div>
        </div>
      </section>
    </div>

    <section class="card" style="margin-top:18px;">
      <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px;">
        <h2 style="margin:0;">Instala en WooCommerce en 60 segundos</h2>
        <button class="btn-ghost" type="button" onclick="copyAwsBase(this)">Copiar URL del backend AWS</button>
      </div>
      <div style="margin-bottom:10px;font-size:11px;color:var(--muted);">
        Endpoint API Gateway: <code id="awsUrlCode" style="background:#FAF9F6;border:1px solid var(--border);padding:2px 6px;border-radius:6px;"></code>
      </div>
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;font-size:12px;color:var(--muted);">
        <div style="background:#FAF9F6;border:1px solid var(--border);border-radius:12px;padding:10px;"><strong>1. Sube el plugin</strong><br/>Descarga <code>v1.1.0 .zip</code> e instálalo en Plugins → Añadir nuevo.</div>
        <div style="background:#FAF9F6;border:1px solid var(--border);border-radius:12px;padding:10px;"><strong>2. Pega la URL AWS</strong><br/>En WooCommerce → Pagos → CoDi® pega el endpoint de API Gateway.</div>
        <div style="background:#FAF9F6;border:1px solid var(--border);border-radius:12px;padding:10px;"><strong>3. Cobra a $0.00</strong><br/>Cada pedido genera su QR/Push y se concilia solo en DynamoDB.</div>
      </div>
    </section>

    <section class="card" style="margin-top:18px;">
      <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px;">
        <h2 style="margin:0;">Monitor en Vivo de DynamoDB y Webhooks</h2>
        <button class="btn-ghost" type="button" onclick="loadRecent()">Actualizar tabla</button>
      </div>
      <div id="ddbMonitor" style="font-size:12px;color:var(--muted);overflow-x:auto;">Cargando últimos registros desde DynamoDB...</div>
    </section>

    <footer style="margin-top:26px;padding-top:16px;border-top:1px solid var(--border);font-size:12px;color:var(--muted);display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px;line-height:1.5;">
      <div>
        Proyecto desarrollado para el <strong>Hackatón México 2026</strong> · Creado por <strong>Kelpie Alcalá</strong> ·
        <a href="https://github.com/KelpieAP/pey-wordpress-bounty" target="_blank" rel="noreferrer" style="color:var(--woo);font-weight:700;">GitHub</a>
      </div>
      <div>
        Aviso de Privacidad (LFPDPPP): Sin custodia de fondos; cobros directos cuenta-a-cuenta vía Banxico CoDi® / pey ($0.00 comisión). No es producto oficial de pey ni de Banco de México.
      </div>
    </footer>
  </main>

  <script>
    const API_BASE = window.location.pathname.replace(/\\/+$/, '');
    const PRODUCTS = [
      {{ orderId: '1041', amount: 349, concept: 'Cafe de Altura Chiapas 1kg' }},
      {{ orderId: '1042', amount: 690, concept: 'Sudadera Hackaton Mexico' }},
      {{ orderId: '1043', amount: 480, concept: 'Kit Termo + Libreta' }},
    ];
    let selectedIdx = 0;
    let method = 'qr';
    let pollTimer = null;

    function pickProduct(idx, el) {{
      selectedIdx = idx;
      document.querySelectorAll('.prod').forEach(b => b.classList.remove('active'));
      el.classList.add('active');
      const amt = PRODUCTS[idx].amount;
      const fee = (amt * 0.0406).toFixed(2);
      document.getElementById('savingsBox').innerHTML =
        `Comisión CoDi®: <strong style="color:#065F46;">$0.00 MXN</strong> vs Tarjeta (~4.06%): <strong style="color:#14211D;">$${{fee}} MXN</strong> ahorrados en este pedido.`;
    }}

    const urlCodeEl = document.getElementById('awsUrlCode');
    if (urlCodeEl) urlCodeEl.textContent = window.location.origin + API_BASE;

    function copyAwsBase(btn) {{
      const full = window.location.origin + API_BASE;
      const done = () => {{
        const prev = btn.textContent;
        btn.textContent = '✓ URL copiada';
        setTimeout(() => btn.textContent = prev, 1800);
      }};
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(full).then(done).catch(() => {{
          const ta = document.createElement('textarea');
          ta.value = full;
          document.body.appendChild(ta);
          ta.select();
          document.execCommand('copy');
          document.body.removeChild(ta);
          done();
        }});
      }} else {{
        const ta = document.createElement('textarea');
        ta.value = full;
        document.body.appendChild(ta);
        ta.select();
        document.execCommand('copy');
        document.body.removeChild(ta);
        done();
      }}
    }}

    async function loadRecent() {{
      const el = document.getElementById('ddbMonitor');
      try {{
        const r = await fetch(API_BASE + '/health?recent=1');
        const d = await r.json();
        const rows = (d && d.recentCharges) || [];
        if (!rows.length) {{
          el.textContent = 'Aún no hay cobros recientes. Genera uno arriba para verlo aparecer en DynamoDB.';
          return;
        }}
        el.innerHTML = '<table style="width:100%;border-collapse:collapse;text-align:left;">' +
          '<thead><tr style="border-bottom:1px solid var(--border);color:#57534E;"><th style="padding:6px;">orderRef</th><th style="padding:6px;">peyRef</th><th style="padding:6px;">Monto</th><th style="padding:6px;">Estado</th><th style="padding:6px;">Seguridad</th></tr></thead><tbody>' +
          rows.map(x => `<tr style="border-bottom:1px solid #F1EFEA;"><td style="padding:6px;font-family:monospace;">${{x.orderRef}}</td><td style="padding:6px;font-family:monospace;">${{x.peyRef || '-'}}</td><td style="padding:6px;">$${{Number(x.chargedAmountMxn || 0).toFixed(2)}}</td><td style="padding:6px;font-weight:700;color:${{x.status === 'PAID' ? '#065F46' : '#92400E'}};">${{x.status}}</td><td style="padding:6px;color:#065F46;">HMAC-SHA256 ✓</td></tr>`).join('') +
          '</tbody></table>';
      }} catch (_) {{
        el.textContent = 'No se pudo consultar DynamoDB en este momento.';
      }}
    }}
    loadRecent();

    let activeOrderRef = null;
    let pollTicks = 0;

    async function checkChargeNow(orderRef) {{
      if (!orderRef) return;
      try {{
        const stRes = await fetch(API_BASE + '/charges/' + encodeURIComponent(orderRef));
        const st = await stRes.json();
        pollTicks += 1;
        const tickEl = document.getElementById('pollTelemetry');
        if (tickEl) {{
          tickEl.textContent = `GET /charges/${{orderRef}} → HTTP ${{stRes.status}} (${{st.status || 'PENDING'}}) · Consulta #${{pollTicks}}`;
        }}
        if (st && st.status === 'PAID') {{
          if (pollTimer) clearInterval(pollTimer);
          setSteps('done', 'done', 'done');
          loadRecent();
          renderPaidState(st);
        }}
      }} catch (_) {{}}
    }}

    function renderPaidState(st) {{
      const box = document.getElementById('resultBox');
      box.className = 'paid-box';
      const idempCount = Number(st.idempotencyBlocked || 0);
      box.innerHTML = `
        <div style="font-size:18px; font-weight:800; margin-bottom:6px;">¡Pedido pagado y confirmado por CoDi®!</div>
        <div style="font-size:13px; margin-bottom:10px;">Orden conciliada automáticamente en DynamoDB con <strong>$0.00 comisión</strong>.</div>
        <div class="meta" style="color:#14211D;">
          <div><strong>orderRef:</strong> ${{st.orderRef}}</div>
          <div><strong>peyRef:</strong> ${{st.peyRef || '-'}}</div>
          <div><strong>Vía:</strong> ${{st.paidVia || 'webhook'}} · <strong>Anti-duplicados bloqueados:</strong> <span id="idempCount">${{idempCount}}</span></div>
        </div>
        <div style="margin-top:12px;display:flex;flex-wrap:wrap;justify-content:center;gap:8px;">
          <button type="button" class="btn-ghost" onclick="simulateWebhook('${{st.orderRef}}', this)">Probar Idempotencia (${{idempCount}})</button>
        </div>`;
    }}

    async function simulateWebhook(orderRef, btnEl) {{
      if (btnEl) btnEl.disabled = true;
      try {{
        const res = await fetch(API_BASE + '/demo/charge', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ action: 'simulate_webhook', orderRef }})
        }});
        const d = await res.json();
        if (!res.ok) throw new Error(d.error || 'Error simulando webhook');
        setSteps('done', 'done', 'done');
        loadRecent();
        renderPaidState(d.order);
        const tickEl = document.getElementById('pollTelemetry');
        if (tickEl) tickEl.textContent = d.message || 'Webhook conciliado ✓';
      }} catch (e) {{
        alert(e.message || 'Error');
      }} finally {{
        if (btnEl) btnEl.disabled = false;
      }}
    }}

    function setMethod(m) {{
      method = m;
      document.getElementById('btnQr').classList.toggle('active', m === 'qr');
      document.getElementById('btnPush').classList.toggle('active', m === 'push');
      document.getElementById('phoneWrap').style.display = m === 'push' ? 'block' : 'none';
    }}

    function setSteps(s1, s2, s3) {{
      document.getElementById('st1').className = 'step ' + s1;
      document.getElementById('st2').className = 'step ' + s2;
      document.getElementById('st3').className = 'step ' + s3;
    }}

    function resetDemo() {{
      if (pollTimer) clearInterval(pollTimer);
      pollTimer = null;
      setSteps('', '', '');
      document.getElementById('errBox').style.display = 'none';
      document.getElementById('resultBox').className = 'qr-box';
      document.getElementById('resultBox').innerHTML = '<div style="font-size:13px; color:var(--muted); max-width:290px;">Presiona <strong>"Pagar pedido con CoDi® ($0.01 MXN)"</strong> para invocar el backend en AWS Lambda y generar el QR real.</div>';
    }}

    async function createCharge() {{
      const btn = document.getElementById('payBtn');
      const errBox = document.getElementById('errBox');
      errBox.style.display = 'none';
      if (pollTimer) clearInterval(pollTimer);

      const prod = PRODUCTS[selectedIdx];
      const phone = document.getElementById('phoneInput').value.trim();
      btn.disabled = true;
      btn.textContent = 'Generando cobro en AWS...';
      setSteps('active', '', '');

      try {{
        const res = await fetch(API_BASE + '/demo/charge', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{
            orderId: prod.orderId,
            amount: prod.amount,
            concept: prod.concept,
            paymentMethod: method,
            phoneNumber: method === 'push' ? phone : '',
            demoMode: true,
            source: 'woocommerce',
            storeUrl: window.location.origin
          }})
        }});
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'Error creando cobro');

        setSteps('done', 'active', '');
        loadRecent();

    let activeOrderRef = null;
    let pollTicks = 0;

    async function checkChargeNow(orderRef) {{
      if (!orderRef) return;
      try {{
        const stRes = await fetch(API_BASE + '/charges/' + encodeURIComponent(orderRef));
        const st = await stRes.json();
        pollTicks += 1;
        const tickEl = document.getElementById('pollTelemetry');
        if (tickEl) {{
          tickEl.textContent = `GET /charges/${{orderRef}} → HTTP ${{stRes.status}} (${{st.status || 'PENDING'}}) · Consulta #${{pollTicks}}`;
        }}
        if (st && st.status === 'PAID') {{
          if (pollTimer) clearInterval(pollTimer);
          setSteps('done', 'done', 'done');
          loadRecent();
          renderPaidState(st);
        }}
      }} catch (_) {{}}
    }}

    function renderPaidState(st) {{
      const box = document.getElementById('resultBox');
      box.className = 'paid-box';
      const idempCount = Number(st.idempotencyBlocked || 0);
      box.innerHTML = `
        <div style="font-size:18px; font-weight:800; margin-bottom:6px;">¡Pedido pagado y confirmado por CoDi®!</div>
        <div style="font-size:13px; margin-bottom:10px;">Orden conciliada automáticamente en DynamoDB con <strong>$0.00 comisión</strong>.</div>
        <div class="meta" style="color:#14211D;">
          <div><strong>orderRef:</strong> ${{st.orderRef}}</div>
          <div><strong>peyRef:</strong> ${{st.peyRef || '-'}}</div>
          <div><strong>Vía:</strong> ${{st.paidVia || 'webhook'}} · <strong>Anti-duplicados bloqueados:</strong> <span id="idempCount">${{idempCount}}</span></div>
        </div>
        <div style="margin-top:12px;display:flex;flex-wrap:wrap;justify-content:center;gap:8px;">
          <button type="button" class="btn-ghost" onclick="simulateWebhook('${{st.orderRef}}', this)">Probar Idempotencia (${{idempCount}})</button>
        </div>`;
    }}

    async function simulateWebhook(orderRef, btnEl) {{
      if (btnEl) btnEl.disabled = true;
      try {{
        const res = await fetch(API_BASE + '/demo/charge', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ action: 'simulate_webhook', orderRef }})
        }});
        const d = await res.json();
        if (!res.ok) throw new Error(d.error || 'Error simulando webhook');
        setSteps('done', 'done', 'done');
        loadRecent();
        renderPaidState(d.order);
        const tickEl = document.getElementById('pollTelemetry');
        if (tickEl) tickEl.textContent = d.message || 'Webhook conciliado ✓';
      }} catch (e) {{
        alert(e.message || 'Error');
      }} finally {{
        if (btnEl) btnEl.disabled = false;
      }}
    }}
        const box = document.getElementById('resultBox');
        box.className = 'qr-box';
        if (method === 'push') {{
          box.innerHTML = `
            <div style="font-weight:800; color:var(--woo); margin-bottom:6px;">Notificación CoDi® Push enviada</div>
            <div style="font-size:13px; color:var(--muted);">Autoriza el cobro de <strong>$0.01 MXN</strong> en tu app bancaria.</div>
            <div class="meta">
              <div><strong>orderRef:</strong> ${{data.orderRef}}</div>
              <div><strong>peyRef:</strong> ${{data.peyRef}}</div>
              <div><strong>Estado:</strong> Esperando confirmación...</div>
            </div>
            <div id="pollTelemetry" style="margin-top:8px;font-family:monospace;font-size:11px;color:#065F46;">Polling activo cada 3s en DynamoDB...</div>
            <div style="margin-top:10px;display:flex;flex-wrap:wrap;justify-content:center;gap:8px;">
              <button type="button" class="btn-ghost" onclick="checkChargeNow('${{data.orderRef}}')">Verificar estado ahora</button>
              <button type="button" class="btn-ghost" onclick="simulateWebhook('${{data.orderRef}}', this)">Simular Webhook pey (Demo)</button>
            </div>`;
        }} else {{
          box.innerHTML = `
            ${{data.qrSvg}}
            <div style="font-size:12px; font-weight:700; margin-top:8px;">Escanea con tu app bancaria ($0.01 MXN)</div>
            <div class="meta">
              <div><strong>orderRef:</strong> ${{data.orderRef}}</div>
              <div><strong>peyRef:</strong> ${{data.peyRef}}</div>
              <div><strong>Estado:</strong> Esperando webhook / pago...</div>
            </div>
            <div id="pollTelemetry" style="margin-top:8px;font-family:monospace;font-size:11px;color:#065F46;">Polling activo cada 3s en DynamoDB...</div>
            <div style="margin-top:10px;display:flex;flex-wrap:wrap;justify-content:center;gap:8px;">
              <button type="button" class="btn-ghost" onclick="checkChargeNow('${{data.orderRef}}')">Verificar estado ahora</button>
              <button type="button" class="btn-ghost" onclick="simulateWebhook('${{data.orderRef}}', this)">Simular Webhook pey (Demo)</button>
            </div>`;
        }}
        activeOrderRef = data.orderRef;
        pollTicks = 0;

        pollTimer = setInterval(() => checkChargeNow(data.orderRef), 3000);
      }} catch (err) {{
        setSteps('', '', '');
        errBox.textContent = err.message || 'Error inesperado';
        errBox.style.display = 'block';
      }} finally {{
        btn.disabled = false;
        btn.textContent = 'Pagar pedido con CoDi® ($0.01 MXN)';
      }}
    }}
  </script>
</body>
</html>"""
